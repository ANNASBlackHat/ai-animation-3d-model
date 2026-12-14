"""Scripted Blender rig for Maya UltraTex GLB.
Fits a humanoid template skeleton to mesh proportions, assigns closest-segment
weights with hard-region overrides (hair/glasses->head, shoes->feet),
exports rigged GLB + pose-test renders. Run with bpy python (headless).
"""
import bpy, math, os, json
from mathutils import Vector

SRC = "/content/Maya_ultratex25.glb"
OUT_GLB = "/content/rigged/Maya_blender_rigged.glb"
OUT_DIR = "/content/rigged/posetests"
os.makedirs("/content/rigged/posetests", exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
mesh_ob = next(o for o in bpy.data.objects if o.type == "MESH")
print("mesh:", mesh_ob.name, "verts", len(mesh_ob.data.vertices), "polys", len(mesh_ob.data.polygons))
vs = [v.co.copy() for v in mesh_ob.data.vertices]
xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
xmin, xmax = min(xs), max(xs); ymin, ymax = min(ys), max(ys); zmin, zmax = min(zs), max(zs)
print("bounds x", xmin, xmax, "y", ymin, ymax, "z", zmin, zmax)
cx = (xmin+xmax)/2

# --- template joint positions (Blender: x right, y depth (front=-y), z up) ---
# Heights estimated from Maya proportions: head top ~zmax, chin ~0.72H, hips ~0.45H (chibi)
def P(x, y, z): return Vector((x, y, z))
joints = {}
joints["hips"]      = P(cx, (ymin+ymax)/2 - 0.01, zmin + 0.44*(zmax-zmin))
joints["spine"]     = P(cx, joints["hips"].y, joints["hips"].z + 0.14*(zmax-zmin))
joints["chest"]     = P(cx, joints["spine"].y, joints["spine"].z + 0.12*(zmax-zmin))
joints["neck"]      = P(cx, joints["chest"].y, joints["chest"].z + 0.10*(zmax-zmin))
joints["head"]      = P(cx, joints["neck"].y, joints["neck"].z + 0.17*(zmax-zmin))
joints["head_end"]  = P(cx, joints["head"].y, zmax - 0.02)
sw = 0.30*(xmax-xmin)
for s, sgn in [("L", -1), ("R", 1)]:
    joints[f"shoulder.{s}"] = P(cx + sgn*0.5*sw, joints["chest"].y, joints["chest"].z + 0.07*(zmax-zmin))
    joints[f"elbow.{s}"]    = P(cx + sgn*1.05*sw, joints["chest"].y - 0.01, joints["chest"].z - 0.16*(zmax-zmin))
    joints[f"wrist.{s}"]    = P(cx + sgn*1.35*sw, joints["chest"].y - 0.01, joints["chest"].z - 0.30*(zmax-zmin))
    joints[f"hand.{s}"]     = P(cx + sgn*1.45*sw, joints[f"wrist.{s}"].y, joints[f"wrist.{s}"].z - 0.07*(zmax-zmin))
    joints[f"hip.{s}"]      = P(cx + sgn*0.35*sw, joints["hips"].y, joints["hips"].z - 0.02)
    joints[f"knee.{s}"]     = P(cx + sgn*0.38*sw, joints[f"hip.{s}"].y, joints["hips"].z - 0.22*(zmax-zmin))
    joints[f"ankle.{s}"]    = P(cx + sgn*0.38*sw, joints[f"hip.{s}"].y, zmin + 0.06)
    joints[f"foot.{s}"]     = P(cx + sgn*0.38*sw, joints[f"hip.{s}"].y - 0.08, zmin + 0.01)

bones_def = [
    ("hips","chest"), ("chest","neck"), ("neck","head"), ("head","head_end"),
    ("chest","shoulder.L"), ("shoulder.L","elbow.L"), ("elbow.L","wrist.L"), ("wrist.L","hand.L"),
    ("chest","shoulder.R"), ("shoulder.R","elbow.R"), ("elbow.R","wrist.R"), ("wrist.R","hand.R"),
    ("hips","hip.L"), ("hip.L","knee.L"), ("knee.L","ankle.L"), ("ankle.L","foot.L"),
    ("hips","hip.R"), ("hip.R","knee.R"), ("knee.R","ankle.R"), ("ankle.R","foot.R"),
]
parent = {"hips": None, "chest": "hips", "neck": "chest", "head": "neck", "head_end": "head"}
for s in "LR":
    parent[f"shoulder.{s}"] = "chest"; parent[f"elbow.{s}"] = f"shoulder.{s}"
    parent[f"wrist.{s}"] = f"elbow.{s}"; parent[f"hand.{s}"] = f"wrist.{s}"
    parent[f"hip.{s}"] = "hips"; parent[f"knee.{s}"] = f"hip.{s}"
    parent[f"ankle.{s}"] = f"knee.{s}"; parent[f"foot.{s}"] = f"ankle.{s}"

arm_data = bpy.data.armatures.new("Armature")
arm_ob = bpy.data.objects.new("Armature", arm_data)
bpy.context.collection.objects.link(arm_ob)
bpy.context.view_layer.objects.active = arm_ob
bpy.ops.object.mode_set(mode="EDIT")
for name, tip_name in bones_def + [("head_end", None)]:
    if name == "head_end": continue
    eb = arm_data.edit_bones.new(name)
    eb.head = joints[name]
    eb.tail = joints[tip_name]
    if parent.get(name):
        eb.parent = arm_data.edit_bones[parent[name]]
bpy.ops.object.mode_set(mode="POSE")

# --- weights: closest segment (with distance falloff), top-4 per vertex ---
segs = []
for name, tip_name in bones_def:
    segs.append((name, joints[name], joints[tip_name]))
def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p-a).dot(ab) / max(ab.length_squared, 1e-9)))
    q = a + ab*t
    return (p-q).length

vg = {}
for name in joints:
    if name in ("head_end",): continue
    vg[name] = mesh_ob.vertex_groups.new(name=name)
head_lo = joints["head"].z - 0.05
foot_hi = zmin + 0.10
H = (zmax - zmin)
for v in mesh_ob.data.vertices:
    p = v.co
    if p.z > head_lo:
        vg["head"].add([v.index], 1.0, "REPLACE"); continue
    if p.z < foot_hi:
        side = "L" if p.x < cx else "R"
        vg[f"foot.{side}"].add([v.index], 1.0, "REPLACE"); continue
    # side-restricted candidates: left-side verts never take right bones (avoid cross-body bleed)
    side_restrict = None
    if p.x < cx - 0.01: side_restrict = "L"
    elif p.x > cx + 0.01: side_restrict = "R"
    cands = []
    for name, a, b in segs:
        if side_restrict and name.endswith("."+("R" if side_restrict=="L" else "L")): continue
        cands.append((seg_dist(p, a, b), name))
    ds = sorted(cands)
    # falloff: keep segments within 0.35H of closest, max 4, weight ~ 1/(d+eps)^2
    dmin = ds[0][0]
    top = [(d, n) for d, n in ds[:4] if d < dmin + 0.35*H] or ds[:1]
    wsum = sum(1.0/(d+1e-4)**2 for d, _ in top)
    for d, name in top:
        vg[name].add([v.index], (1.0/(d+1e-4)**2)/wsum, "REPLACE" if name==top[0][1] else "ADD")

mod = mesh_ob.modifiers.new("Armature", "ARMATURE")
mod.object = arm_ob
mesh_ob.parent = arm_ob
for ob in bpy.data.objects: ob.select_set(False)
mesh_ob.select_set(True); arm_ob.select_set(True)
bpy.context.view_layer.objects.active = arm_ob
os.makedirs("/content/rigged", exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", export_apply=True, export_yup=True)
print("exported", OUT_GLB, os.path.getsize(OUT_GLB))

# --- pose tests ---
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 640; scene.render.resolution_y = 800
scene.render.film_transparent = False
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1,1,1,1); bg.inputs[1].default_value = 1.2
sun_data = bpy.data.lights.new("Sun", "SUN"); sun_data.energy = 3
sun = bpy.data.objects.new("Sun", sun_data); scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data); scene.collection.objects.link(cam)
scene.camera = cam
center = Vector((cx, (ymin+ymax)/2, (zmin+zmax)/2))
cam_data.type = "ORTHO"; cam_data.ortho_scale = (zmax-zmin)*1.25

def set_cam(az_deg):
    a = math.radians(az_deg)
    cam.location = center + Vector((math.sin(a)*5, -math.cos(a)*5, 0.15))
    d = (center - cam.location).normalized()
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

def reset_pose():
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1,0,0,0); pb.location = (0,0,0); pb.scale = (1,1,1)
    bpy.context.view_layer.update()

def rot(bone, axis, deg):
    # rotate in bone-local space: Y = along bone, X/Z = swing axes (roll-independent enough for tests)
    pb = arm_ob.pose.bones[bone]
    pb.rotation_mode = "QUATERNION"
    from mathutils import Quaternion
    q = Quaternion((1,0,0), math.radians(deg)).to_track_quat(axis, "Y") if False else None
    # local axis rotation: build quaternion for rotation about local axis vector
    ax = {"X": Vector((1,0,0)), "Y": Vector((0,1,0)), "Z": Vector((0,0,1))}[axis]
    dq = Quaternion(ax, math.radians(deg))
    pb.rotation_quaternion = dq @ pb.rotation_quaternion

poses = {
    "rest": [],
    "arm_raise_R": [("shoulder.R","X",140)],
    "elbow_bend_R": [("shoulder.R","X",60),("elbow.R","X",-90)],
    "head_turn": [("head","Y",45),("neck","Y",20)],
    "leg_lift_R": [("hip.R","X",-70),("knee.R","X",30)],
    "crouch": [("hip.L","X",-60),("hip.R","X",-60),("knee.L","X",80),("knee.R","X",80),("chest","X",20)],
}
for pname, ops in poses.items():
    reset_pose()
    for b, ax, dg in ops: rot(b, ax, dg)
    # hips lift for crouch so feet stay near ground-ish
    if pname == "crouch":
        arm_ob.pose.bones["hips"].location.z = -0.18*(zmax-zmin)
    bpy.context.view_layer.update()
    for az, aname in [(0,"front"),(90,"side")]:
        set_cam(az)
        scene.render.filepath = f"{OUT_DIR}/{pname}_{aname}.png"
        bpy.ops.render.render(write_still=True)
    print("rendered pose", pname)
print("RIG_DONE")
