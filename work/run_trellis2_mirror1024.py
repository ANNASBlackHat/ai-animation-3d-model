import re, os, shutil, time
from gradio_client import Client, handle_file

tok = re.findall(r"hf_[A-Za-z0-9]{20,}", open(os.path.expanduser("~/.zshrc")).read())[0]
client = Client("prithivMLmods/TRELLIS.2-Text-to-3D", token=tok, verbose=True)

print("preprocess...", flush=True)
pre = client.predict(handle_file("outputs/Maya_sf3d_input.png"), api_name="/preprocess_image")
pre_path = pre["path"] if isinstance(pre, dict) else pre
shutil.copy(pre_path, "work/prepped/Maya_trellis_mirror_input.png")
print("preprocessed ->", pre_path, flush=True)

seed = client.predict(False, 42, api_name="/get_seed")
print("seed:", seed, flush=True)

t0 = time.time()
print("generate_3d 1024 (texture 2048)...", flush=True)
result = client.predict(
    handle_file("work/prepped/Maya_trellis_mirror_input.png"),
    seed, "1024", 150000, 2048,
    7.5, 0.7, 12, 5.0,
    7.5, 0.5, 12, 3.0,
    1.0, 0.0, 12, 3.0,
    api_name="/generate_3d",
)
print("done in", round(time.time()-t0), "s ->", result, flush=True)
glb = result[1]
path = glb["path"] if isinstance(glb, dict) else glb
out = "outputs/Maya_trellis2_mirror1024.glb"
shutil.copy(path, out)
print("SAVED", out, os.path.getsize(out), flush=True)
print("TRELLIS_MIRROR_DONE", flush=True)
