import json

def md(src): return {"cell_type": "markdown", "id": None, "metadata": {}, "source": src.splitlines(True)}
def code(src): return {"cell_type": "code", "execution_count": None, "id": None, "metadata": {}, "outputs": [], "source": src.splitlines(True)}

trellis_builder = open("work/workflow_trellis_coarse.py").read()
refine_builder = open("work/workflow_direct3d_refine.py").read()
refine1536_builder = open("work/workflow_direct3d_1536.py").read()

cells = []
cells.append(md("""# Direct3D-V3 on free Colab (T4) — TRELLIS.2 coarse + Direct3D-V3 refine

Goal: one image -> coarse GLB (TRELLIS.2, geometry only) -> refined GLBs (Direct3D-V3 512/1024, optional 1536), ComfyUI headless via API. No paid runtimes/APIs.
Measured on this repo's run (2026-12-13, ComfyUI 0.48.0): coarse 90s / 6.1GB VRAM, refine 512+1024 225s / 7.9GB VRAM, 1536 717s / 10.6GB VRAM. See `outputs/DIRECT3D_V3_REPORT.md`.
Licenses: TRELLIS.2/Direct3D-V3 weights MIT per brief; DINOv3 encoder under Meta's DINOv3 License — review before commercial use.
"""))
cells.append(code("""# 1. Hardware check (brief step 1)
import torch, os, subprocess, sys
print("python", sys.version)
print("torch", torch.__version__, "cuda", torch.cuda.is_available())
assert torch.cuda.is_available(), "No GPU assigned - stop here (brief step 1)"
p = torch.cuda.get_device_properties(0)
print("GPU", p.name, "VRAM GiB", round(p.total_memory/2**30, 2))
print("RAM GB", round(os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')/1e9, 1))
print(subprocess.run(["df","-h","/content"], capture_output=True, text=True).stdout)
"""))
cells.append(code("""# 2. Install latest ComfyUI (brief step 2) + record version
import os, subprocess
if not os.path.isdir("/content/ComfyUI"):
    subprocess.run(["git","clone","--depth","1","https://github.com/Comfy-Org/ComfyUI.git"], cwd="/content", check=True)
    subprocess.run(["pip","install","-r","requirements.txt"], cwd="/content/ComfyUI", check=False)
ver = subprocess.run(["git","-C","/content/ComfyUI","log","--oneline","-1"], capture_output=True, text=True).stdout.strip()
print("ComfyUI git:", ver)
"""))
cells.append(code("""# 3. Download only needed files (brief step 3). ~13.7 GB total; texture VAE + Pixal3D/MoGe not needed (geometry-only coarse).
import os, subprocess
M = "/content/ComfyUI/models"
def dl(url, rel):
    dst = os.path.join(M, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        subprocess.run(["wget","-q","-O",dst,url], check=True)
    print(rel, round(os.path.getsize(dst)/1e9,2), "GB")
dl("https://huggingface.co/Comfy-Org/TRELLIS.2/resolve/main/diffusion_models/trellis_2_int8_convrot.safetensors","diffusion_models/trellis_2_int8_convrot.safetensors")
dl("https://huggingface.co/Comfy-Org/TRELLIS.2/resolve/main/vae/trellis_2_shape_vae_bf16.safetensors","vae/trellis_2_shape_vae_bf16.safetensors")
dl("https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/clip_vision/dino_v3_L_naf_fp32.safetensors","clip_vision/dino_v3_L_naf_fp32.safetensors")
dl("https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors","background_removal/birefnet.safetensors")
dl("https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/diffusion_models/direct3d_v3_512_int8_convrot.safetensors","diffusion_models/direct3d_v3_512_int8_convrot.safetensors")
dl("https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/diffusion_models/direct3d_v3_1024_int8_convrot.safetensors","diffusion_models/direct3d_v3_1024_int8_convrot.safetensors")
dl("https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/diffusion_models/direct3d_v3_1536_int8_convrot.safetensors","diffusion_models/direct3d_v3_1536_int8_convrot.safetensors")
dl("https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/clip_vision/dino_v3_vit_h_bf16.safetensors","clip_vision/dino_v3_vit_h_bf16.safetensors")
"""))
cells.append(code("""# 4. Start ComfyUI headless (NO --use-ck-attention) + helpers to submit/poll workflows with peak-VRAM sampling
import subprocess, os, time, json, urllib.request, threading
BASE = "http://127.0.0.1:8188"
def server_up():
    try:
        json.load(urllib.request.urlopen(BASE + "/object_info", timeout=5)); return True
    except Exception: return False
if not server_up():
    os.chdir("/content/ComfyUI")
    subprocess.Popen(["python3","main.py","--listen","127.0.0.1","--port","8188","--preview-method","none"],
                     stdout=open("/content/comfy_server.log","w"), stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        time.sleep(5)
        if server_up(): break
oi = json.load(urllib.request.urlopen(BASE + "/object_info", timeout=30))
for need in ["Direct3DV3Conditioning","Direct3DV3UpsampleStage","Direct3DV3Decode","Trellis2Conditioning","VaeDecodeStructureTrellis2"]:
    assert need in oi, f"missing node {need} - check ComfyUI version"
print("nodes verified, total:", len(oi))

_peak = {"vram": 0}
_stop = threading.Event()
def _sample():
    while not _stop.is_set():
        try:
            out = subprocess.run(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10).stdout
            _peak["vram"] = max(_peak["vram"], int(out.splitlines()[0]))
        except Exception: pass
        time.sleep(2)
def run_prompt(payload, label):
    _peak["vram"] = 0; _stop.clear()
    th = threading.Thread(target=_sample, daemon=True); th.start()
    t0 = time.time()
    req = urllib.request.Request(BASE + "/prompt", data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"})
    pid = json.load(urllib.request.urlopen(req, timeout=60))["prompt_id"]
    print(label, "prompt_id", pid, flush=True)
    while True:
        time.sleep(5)
        h = json.load(urllib.request.urlopen(f"{BASE}/history/{pid}", timeout=30))
        if pid in h: break
    _stop.set(); wall = round(time.time()-t0)
    st = h[pid]["status"]
    print(f"{label}: wall={wall}s peakVRAM={_peak['vram']}MB completed={st.get('completed')}")
    print("outputs:", json.dumps(h[pid].get("outputs"))[:800])
    assert st.get("completed"), f"{label} FAILED - see /content/comfy_server.log"
    return h[pid]["outputs"]
def free_models():
    req = urllib.request.Request(BASE + "/free", data=json.dumps({"unload_models":True,"free_memory":True}).encode(), headers={"Content-Type":"application/json"}, method="POST")
    print("free:", urllib.request.urlopen(req, timeout=60).status); time.sleep(3)
"""))
cells.append(md("## Stage 1 — TRELLIS.2 coarse geometry (grid 32, texture skipped)\nUpload your square input image to `/content/ComfyUI/input/Maya_square.png` first (e.g. via the Colab file pane or `files.upload()`), adjusting `image_name` below."))
cells.append(code(trellis_builder + "\n\noutputs = run_prompt(build(image_name='Maya_square.png'), 'trellis-coarse')\n"))
cells.append(md("## Stage 2 — free memory, then Direct3D-V3 refine 512 -> 1024 (15 steps, CFG 4, denoise 1.0)"))
cells.append(code("""# copy coarse GLB into input/3d so Load3DAdvanced can select it
import glob, os, shutil
coarse = sorted(glob.glob("/content/ComfyUI/output/3d/coarse_trellis2_Maya_*.glb"))[-1]
os.makedirs("/content/ComfyUI/input/3d", exist_ok=True)
shutil.copy(coarse, "/content/ComfyUI/input/3d/coarse_trellis2_Maya.glb")
print("staged", coarse)
free_models()
"""))
cells.append(code(refine_builder + "\n\noutputs = run_prompt(build(image_name='Maya_square.png'), 'direct3d-refine')\n"))
cells.append(md("## Optional Stage 3 — 1536 (only if 1024 succeeded with memory to spare)\nMeasured here: 717s, peak VRAM 10,607MB, RAM available dipped to ~3.6GB. Conditioning starts at 1024, then upsamples to 1536."))
cells.append(code("# free_models()  # uncomment if RAM/VRAM not already freed by previous stage\n" + refine1536_builder + "\n\n# outputs = run_prompt(build(image_name='Maya_square.png'), 'direct3d-1536')  # uncomment to run\n"))
cells.append(code("""# 5. Collect outputs
import glob
for f in sorted(glob.glob("/content/ComfyUI/output/3d/*.glb")):
    print(f)
print("Done. Report per stage: wall time (printed above), peak VRAM (printed above),")
print("download sizes (cell 3), and copy any server-log errors verbatim into your report.")
"""))

for i, c in enumerate(cells):
    c["id"] = f"cell{i:02d}"
nb = {"nbformat": 4, "nbformat_minor": 5,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "cells": cells}
import os
os.makedirs("notebooks", exist_ok=True)
out = "notebooks/Direct3D-V3_free_Colab.ipynb"
json.dump(nb, open(out, "w"), indent=1)
print("wrote", out, "cells:", len(cells))
# validate
nb2 = json.load(open(out))
assert nb2["nbformat"] == 4 and len(nb2["cells"]) == len(cells)
print("validated json, nbformat", nb2["nbformat"])
