import json, urllib.request
data = json.load(urllib.request.urlopen("http://127.0.0.1:8188/object_info", timeout=60))
def types_of(sec):
    out=[]
    for v in sec.values():
        t=v[0] if isinstance(v,list) and v else str(v)
        out.append(t)
    return out
print("== nodes outputting MESH with FILE_3D-ish inputs ==")
for k,v in sorted(data.items()):
    outs = v.get("output") or []
    if "MESH" not in outs: continue
    ins = []
    for sect in ["required","optional"]:
        ins += types_of(v.get("input",{}).get(sect,{}))
    if any("FILE_3D" in str(t) or "LOAD" in str(t) for t in ins):
        print(k, "| inputs:", ins, "| outputs:", outs)
print("\n== nodes with 'mesh' in name (load/import/convert) ==")
for k in sorted(data.keys()):
    lk=k.lower()
    if "mesh" in lk and any(w in lk for w in ["load","import","convert","file","from"]):
        v=data[k]
        ins=[]
        for sect in ["required","optional"]:
            ins += types_of(v.get("input",{}).get(sect,{}))
        print(k, "| in:", ins, "| out:", v.get("output"))
