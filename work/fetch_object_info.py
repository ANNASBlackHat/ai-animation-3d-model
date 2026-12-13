import json, urllib.request, sys
url = "http://127.0.0.1:8188/object_info"
try:
    data = json.load(urllib.request.urlopen(url, timeout=30))
except Exception as e:
    print("FETCH_FAILED", e); sys.exit(1)
keys = sorted(data.keys())
print("TOTAL_NODES", len(keys))
for kw in ["trellis", "direct3d", "pixal", "moge", "background", "mesh", "voxel", "dino"]:
    hits = [k for k in keys if kw in k.lower()]
    print(f"\n== {kw} ({len(hits)}) ==")
    for h in hits:
        print(" ", h)
# save full filtered info for relevant nodes
keep = {k: data[k] for k in keys if any(w in k.lower() for w in ["trellis","direct3d","pixal","moge","voxel","mesh","backgroundremoval","removebackground"])}
json.dump(keep, open("/content/object_info_filtered.json", "w"), indent=1)
print("saved /content/object_info_filtered.json nodes:", len(keep))
