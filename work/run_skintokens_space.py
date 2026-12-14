import re, os, shutil, time
from gradio_client import Client, handle_file

tok = re.findall(r"hf_[A-Za-z0-9]{20,}", open(os.path.expanduser("~/.zshrc")).read())[0]
client = Client("VAST-AI/SkinTokens", token=tok, verbose=True)
t0 = time.time()
result = client.predict(
    [handle_file("outputs/Maya_direct3d100k_ultratex25.glb")],
    5, 0.95, 1.0, 2.0, 10,
    False, False, False,
    "experiments/articulation_xl_quantization_256_token_4/grpo_1400.ckpt",
    "None",
    api_name="/run_gradio",
)
print("done in", round(time.time()-t0), "s ->", result, flush=True)
status, files = result
path = files[0]["path"] if isinstance(files, list) and files else files
out = "outputs/Maya_skintokens_rigged.glb"
shutil.copy(path, out)
print("SAVED", out, os.path.getsize(out), flush=True)
print("SKINTOKENS_DONE", flush=True)
