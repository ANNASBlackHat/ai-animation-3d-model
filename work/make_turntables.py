import os, sys
sys.path.insert(0, "work")
from render_views import render_one, load_mesh
from PIL import Image

os.makedirs("outputs/comparisons/turntable_frames", exist_ok=True)
os.makedirs("outputs/comparisons", exist_ok=True)

JOBS = [
    ("outputs/Maya_trellis2_mirror1024.glb", "Maya_trellis2"),
    ("outputs/Maya_sf3d_30k.glb", "Maya_sf3d"),
]

for path, tag in JOBS:
    mesh = load_mesh(path)
    frames = []
    for az in range(0, 360, 30):
        fp = f"outputs/comparisons/turntable_frames/{tag}_{az:03d}.png"
        if not os.path.exists(fp):
            render_one(mesh, az, fp, figsize=(4, 5.3), dpi=110)
        im = Image.open(fp).convert("RGB")
        # trim white borders consistently per frame set is fine; resize width 480
        im = im.resize((480, int(480*im.height/im.width)), Image.LANCZOS)
        frames.append(im)
    out = f"outputs/comparisons/{tag}_turntable.gif"
    frames[0].save(out, save_all=True, append_images=frames[1:],
                   duration=140, loop=0, optimize=True)
    print("saved", out, os.path.getsize(out), flush=True)
print("TURNTABLES_DONE")
