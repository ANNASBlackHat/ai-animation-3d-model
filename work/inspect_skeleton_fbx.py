import bpy, json, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="/content/UniRig/results/Maya_skeleton.fbx")
out = {"objects": [], "armatures": []}
for ob in bpy.data.objects:
    info = {"name": ob.name, "type": ob.type, "loc": [round(float(x),4) for x in ob.location]}
    if ob.type == "ARMATURE":
        bones = []
        for b in ob.data.bones:
            bones.append({"name": b.name, "parent": b.parent.name if b.parent else None,
                          "head": [round(float(x),4) for x in b.head_local],
                          "tail": [round(float(x),4) for x in b.tail_local]})
        info["bones"] = bones
        out["armatures"].append(info)
    elif ob.type == "MESH":
        me = ob.data
        info["verts"] = len(me.vertices)
        info["polys"] = len(me.polygons)
        import mathutils
        ws = [ob.matrix_world @ v.co for v in me.vertices[:2000]]
        if ws:
            xs=[v.x for v in ws]; ys=[v.y for v in ws]; zs=[v.z for v in ws]
            info["sample_bounds"] = {"x":[round(min(xs),3),round(max(xs),3)],"y":[round(min(ys),3),round(max(ys),3)],"z":[round(min(zs),3),round(max(zs),3)]}
    out["objects"].append(info)
json.dump(out, open("/content/skeleton_info.json","w"), indent=1)
print(json.dumps(out, indent=1)[:8000])
print("SKELETON_INFO_DONE")
