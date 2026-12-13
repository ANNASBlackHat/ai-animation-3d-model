import re, os, shutil, time, sys
from gradio_client import Client, handle_file

tok = re.findall(r"hf_[A-Za-z0-9]{20,}", open(os.path.expanduser("~/.zshrc")).read())[0]
print("token loaded (len)", len(tok), flush=True)
client = Client("microsoft/TRELLIS.2", token=tok, verbose=True)

src = "outputs/Maya_sf3d_input.png"
print("preprocess...", flush=True)
pre = client.predict(handle_file(src), api_name="/preprocess_image")
pre_path = pre["path"] if isinstance(pre, dict) else pre
print("preprocessed ->", pre_path, flush=True)
shutil.copy(pre_path, "work/prepped/Maya_trellis_input.png")

print("start_generation seed=42...", flush=True)
seed, _ = client.predict(False, 42, api_name="/start_generation")
print("seed:", seed, flush=True)

t0 = time.time()
print("generate_glb 1024_cascade ... (queue+gen may take minutes)", flush=True)
result = client.predict(
    handle_file("work/prepped/Maya_trellis_input.png"),
    seed,
    "1024",
    7.5, 0.7, 12, 5.0,      # sparse structure
    7.5, 0.5, 12, 3.0,      # shape slat
    1.0, 0.0, 12, 3.0,      # tex slat
    300000,                  # decimation_target
    2048,                    # texture_size
    api_name="/generate_glb",
)
print("generate done in", round(time.time()-t0), "s ->", result, flush=True)
path = result["path"] if isinstance(result, dict) else result
out = "outputs/Maya_trellis2_1024.glb"
shutil.copy(path, out)
print("SAVED", out, os.path.getsize(out), flush=True)
print("TRELLIS2_DONE", flush=True)
