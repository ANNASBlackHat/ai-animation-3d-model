import re, os, shutil, time
from gradio_client import Client, handle_file

tok = re.findall(r"hf_[A-Za-z0-9]{20,}", open(os.path.expanduser("~/.zshrc")).read())[0]
client = Client("prithivMLmods/TRELLIS.2-Text-to-3D", token=tok, verbose=False)

NAMES = ["Troy", "Albert-Einstein", "Specialist"]
for name in NAMES:
    print(f"=== {name} ===", flush=True)
    t0 = time.time()
    try:
        pre = client.predict(handle_file(f"work/prepped/{name}_square.png"), api_name="/preprocess_image")
        pre_path = pre["path"] if isinstance(pre, dict) else pre
        local_pre = f"work/prepped/{name}_trellis_input.png"
        shutil.copy(pre_path, local_pre)
        print(f"[{name}] preprocessed", flush=True)
        seed = client.predict(False, 42, api_name="/get_seed")
        result = client.predict(
            handle_file(local_pre),
            seed, "1024", 150000, 2048,
            7.5, 0.7, 12, 5.0,
            7.5, 0.5, 12, 3.0,
            1.0, 0.0, 12, 3.0,
            api_name="/generate_3d",
        )
        glb = result[1]
        path = glb["path"] if isinstance(glb, dict) else glb
        out = f"outputs/{name}_trellis2_1024.glb"
        shutil.copy(path, out)
        print(f"[{name}] SAVED {out} {os.path.getsize(out)} bytes in {round(time.time()-t0)}s", flush=True)
    except Exception as e:
        print(f"[{name}] FAILED: {type(e).__name__}: {e}", flush=True)
print("ALL_DONE", flush=True)
