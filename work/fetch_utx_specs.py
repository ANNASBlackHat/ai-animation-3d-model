import json, urllib.request
data = json.load(urllib.request.urlopen("http://127.0.0.1:8188/object_info", timeout=60))
want = ["UTXLoadMeshV2","UTXUnwrapMeshUVV25","UTXPrepareTextureV25","UTXTextEncode",
        "UTXGenerateTextureViewsV23","UTXFastSurfaceTextureBaker","UnetLoaderGGUF","CLIPLoaderGGUF"]
out = {}
for k in want:
    if k in data: out[k] = data[k]
    else: print("MISSING", k)
json.dump(out, open("/content/utx_specs.json", "w"), indent=1)
for k, v in out.items():
    print(f"\n=== {k} ===")
    for sect in ["required", "optional"]:
        for ik, iv in v.get("input", {}).get(sect, {}).items():
            print(f"  [{sect}] {ik} = {str(iv)[:260]}")
    print("  outputs:", v.get("output"), v.get("output_name"))
