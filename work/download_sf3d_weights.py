import subprocess, sys
VENV="/content/venvs/sf3d"
subprocess.run([f"{VENV}/bin/pip","install","-q","huggingface_hub"], check=False)
r=subprocess.run([f"{VENV}/bin/huggingface-cli","download","patrickbdevaney/stable-fast-3d","--local-dir","/content/ckpts/sf3d"], capture_output=True, text=True)
print(r.stdout[-2000:]); print(r.stderr[-2000:]); print("rc", r.returncode)
print(open("/content/sf3d_weights.log").read()[-500:] if False else "")
