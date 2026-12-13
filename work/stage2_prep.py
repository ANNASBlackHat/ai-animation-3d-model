import json, urllib.request, shutil, os, subprocess, time
# Get3DComponents spec
data = json.load(urllib.request.urlopen("http://127.0.0.1:8188/object_info", timeout=60))
n = data["Get3DComponents"]
print("Get3DComponents inputs:", json.dumps(n.get("input"), indent=1)[:1200])
print("outputs:", n.get("output"), n.get("output_name"))
# stage coarse glb into input/3d
os.makedirs("/content/ComfyUI/input/3d", exist_ok=True)
src = "/content/ComfyUI/output/3d/coarse_trellis2_Maya_00001_.glb"
dst = "/content/ComfyUI/input/3d/coarse_trellis2_Maya.glb"
shutil.copy(src, dst)
print("copied", dst, os.path.getsize(dst))
# free models
req = urllib.request.Request("http://127.0.0.1:8188/free", data=json.dumps({"unload_models": True, "free_memory": True}).encode(), headers={"Content-Type": "application/json"}, method="POST")
print("free resp", urllib.request.urlopen(req, timeout=60).status)
time.sleep(3)
print(subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv"], capture_output=True, text=True).stdout)
print(subprocess.run(["bash", "-c", "ps aux | grep '[m]ain.py'"], capture_output=True, text=True).stdout)
