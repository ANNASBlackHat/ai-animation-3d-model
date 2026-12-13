import subprocess, os
os.chdir("/content")
for name, url in [
    ("stable-fast-3d", "https://github.com/Stability-AI/stable-fast-3d.git"),
    ("InstantMesh", "https://github.com/TencentARC/InstantMesh.git"),
]:
    if not os.path.exists(name):
        print("CLONE", name, flush=True)
        r = subprocess.run(["git","clone","--depth","1",url,name], capture_output=True, text=True)
        print(r.stdout[-2000:], r.stderr[-2000:])
    else:
        print("exists", name)
for d in ["stable-fast-3d","InstantMesh"]:
    print("\n===", d, "===")
    for f in sorted(os.listdir(d)):
        print(f)
    for fn in ["README.md","requirements.txt","environment.yaml","setup.py","pyproject.toml"]:
        p=os.path.join(d,fn)
        if os.path.exists(p):
            print(f"\n--- {p} (first 4000 chars) ---")
            print(open(p,errors="ignore").read()[:4000])
