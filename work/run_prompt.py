"""Submit a ComfyUI API workflow, poll history, sample peak VRAM/RAM. Usage: run_prompt.py <workflow.json> <label>"""
import json, sys, time, threading, subprocess, urllib.request, urllib.error, os

BASE = "http://127.0.0.1:8188"
wf_path, label = sys.argv[1], sys.argv[2]
payload = json.load(open(wf_path))

peak = {"vram_mb": 0, "ram_mb": 0}
stop = threading.Event()
def sample():
    while not stop.is_set():
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=10).stdout.strip()
            peak["vram_mb"] = max(peak["vram_mb"], int(out.splitlines()[0]))
        except Exception:
            pass
        try:
            for line in open("/proc/meminfo"):
                if line.startswith("MemAvailable:"):
                    avail = int(line.split()[1]) // 1024
                    total = 13600
                    peak["ram_mb"] = max(peak["ram_mb"], total - avail)
                    break
        except Exception:
            pass
        time.sleep(2)

t = threading.Thread(target=sample, daemon=True); t.start()
t0 = time.time()
data = json.dumps(payload).encode()
req = urllib.request.Request(BASE + "/prompt", data=data, headers={"Content-Type": "application/json"})
try:
    resp = json.load(urllib.request.urlopen(req, timeout=60))
except urllib.error.HTTPError as e:
    print(f"[{label}] PROMPT_REJECTED http {e.code}: {e.read().decode()[:3000]}", flush=True)
    stop.set(); sys.exit(2)
pid = resp["prompt_id"]
print(f"[{label}] prompt_id={pid} node_errors={resp.get('node_errors')}", flush=True)
status = None
while True:
    time.sleep(5)
    try:
        h = json.load(urllib.request.urlopen(f"{BASE}/history/{pid}", timeout=30))
    except Exception as e:
        print(f"[{label}] poll error {e}", flush=True); continue
    if pid in h:
        status = h[pid]["status"]
        break
stop.set()
wall = round(time.time() - t0)
print(f"[{label}] WALL_SECONDS={wall} PEAK_VRAM_MB={peak['vram_mb']} PEAK_RAM_USED_MB~{peak['ram_mb']}", flush=True)
print(f"[{label}] STATUS completed={status.get('completed')} messages_tail={str(status.get('messages'))[-1200:]}", flush=True)
print(f"[{label}] OUTPUTS={json.dumps(h[pid].get('outputs'))[:2000]}", flush=True)
if not status.get("completed"):
    print(f"[{label}] FAILED", flush=True); sys.exit(1)
print(f"[{label}] SUCCESS", flush=True)
