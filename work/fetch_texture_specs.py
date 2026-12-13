import json, urllib.request
data = json.load(urllib.request.urlopen("http://127.0.0.1:8188/object_info", timeout=60))
want = ["PaintMesh","BakeTextureFromVoxel","UnwrapMesh","ApplyTextureToMesh","VaeDecodeTextureTrellis",
        "BakeNormalMapFromMesh","BakeAmbientOcclusion","MeshSmoothNormals","DecimateMesh","Get3DComponents"]
out = {}
for k in want:
    if k in data: out[k] = data[k]
    else: print("MISSING", k)
json.dump(out, open("/content/texture_specs.json", "w"), indent=1)
for k, v in out.items():
    print(f"\n=== {k} ===")
    for sect in ["required", "optional"]:
        for ik, iv in v.get("input", {}).get(sect, {}).items():
            print(f"  [{sect}] {ik} = {str(iv)[:220]}")
    print("  outputs:", v.get("output"), v.get("output_name"))
print("\nLoad3DAdvanced options:", data["Load3DAdvanced"]["input"]["required"]["model_file"][1]["options"])
