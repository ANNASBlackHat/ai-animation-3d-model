import json, numpy as np
import trimesh as tm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
import sys
sys.path.insert(0, "work")
from render_views import get_faces_colors

skel = json.load(open("work/skeleton_info.json"))
bones = skel["armatures"][0]["bones"]
# Blender coords: x right, y depth(front -), z up. Mesh GLB via trimesh: y up.
# Convert bone heads: glb = (x, z, -y)  [blender x->glb x, blender z->glb y, blender y->glb -z]
def b2g(p): return np.array([p[0], p[2], -p[1]], dtype=float)
heads = {b["name"]: b2g(b["head"]) for b in bones}
tails = {b["name"]: b2g(b["tail"]) for b in bones}

mesh = tm.load("outputs/Maya_direct3d100k_ultratex25.glb", force="scene").dump(concatenate=True)
verts = np.asarray(mesh.vertices, dtype=float)
faces = mesh.faces
colors = get_faces_colors(mesh)
# mesh extents: check orientation (expected y up, height ~1.0)
print("mesh extents", mesh.extents, "bounds", mesh.bounds)

def view(name, az_deg):
    # az rotation about up-axis (y in glb coords)
    tri = verts[faces]
    n = np.asarray(mesh.face_normals, dtype=float)
    azr = np.radians(az_deg)
    # rotate around Y axis (up): x' = x cos + z sin ; z' = -x sin + z cos
    def rot(v):
        c, s = np.cos(azr), np.sin(azr)
        x = v[...,0]*c + v[...,2]*s
        z = -v[...,0]*s + v[...,2]*c
        return np.stack([x, v[...,1], z], axis=-1)
    v = rot(tri); nn = rot(n)
    xy = v[:,:,[0,1]]  # x, up(y)
    depth = v[:,:,2].mean(axis=1)
    light = np.array([0.4, 0.6, -1.0]); light = light/np.linalg.norm(light)
    diff = np.clip(nn @ light, 0, 1)
    fc = colors.copy(); fc[:,:3] = np.clip(fc[:,:3]*(0.55+0.45*diff)[:,None],0,255)/255.0; fc[:,3]=1.0
    order = np.argsort(depth)  # far first (camera at -z after rot? painter with ascending depth)
    # bone segments in view space
    segs = []; nodes = []
    H = np.array([heads[b] for b in heads])
    T = np.array([tails[b] for b in tails])
    Hr = rot(H); Tr = rot(T)
    name_list = list(heads.keys())
    for i,bn in enumerate(name_list):
        segs.append([Hr[i,[0,1]], Tr[i,[0,1]]]); nodes.append(Hr[i,[0,1]])
    fig, ax = plt.subplots(figsize=(6,8))
    poly = PolyCollection(xy[order], facecolors=fc[order], edgecolors="none", linewidths=0)
    ax.add_collection(poly)
    lc = LineCollection(segs, colors="red", linewidths=2.2)
    ax.add_collection(lc)
    nodes = np.array(nodes)
    ax.scatter(nodes[:,0], nodes[:,1], s=26, c="yellow", edgecolors="black", linewidths=0.7, zorder=5)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"Maya UltraTex mesh + UniRig skeleton (az={az_deg})", fontsize=13)
    out = f"outputs/renders/skeleton_{name}.png"
    fig.savefig(out, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig); print("saved", out)

view("front", 180)
view("side", 90)
view("back", 0)
# numeric joint report: sort bones by height desc
print("\nBones by height (head y desc):")
for b in sorted(bones, key=lambda b: -b["head"][2])[:60]:
    h=heads[b["name"]]
    print(f" {b['name']:10s} parent={str(b['parent']):10s} head(glb)=({h[0]:.2f},{h[1]:.2f},{h[2]:.2f})")
