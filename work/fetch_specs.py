import json, urllib.request
data = json.load(urllib.request.urlopen("http://127.0.0.1:8188/object_info", timeout=60))
want = ["Save3DAdvanced","ImageCropToMask","CFGOverride","RescaleCFG","ModelSamplingSD3",
        "CLIPVisionLoader","UNETLoader","VAELoader","LoadImage","MaskPreview","PreviewImage"]
out = {}
for k in want:
    if k in data: out[k] = data[k]
    else: print("MISSING", k)
# search load mesh nodes
cands = [k for k in data.keys() if ("load" in k.lower() and "mesh" in k.lower()) or "3d" in k.lower() or k.lower()=="loadmesh"]
print("LOAD3D_CANDIDATES", cands)
for k in cands:
    out[k] = data[k]
for k in ["SaveGLB","SaveMesh","ExportGLB"]:
    if k in data: out[k]=data[k]
json.dump(out, open("/content/specs.json","w"), indent=1)
print("saved", len(out), "nodes")
for k,v in out.items():
    print(f"\n=== {k} ===")
    inp = v.get("input", {})
    for sect in ["required","optional"]:
        for ik, iv in inp.get(sect, {}).items():
            print(f"  [{sect}] {ik} = {str(iv)[:200]}")
    print("  outputs:", v.get("output"), v.get("output_name"))
