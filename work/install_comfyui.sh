#!/bin/bash
set -x
cd /content
git clone --depth 1 https://github.com/Comfy-Org/ComfyUI.git
cd /content/ComfyUI
git log --oneline -1 > /content/comfyui_version.txt
cat /content/comfyui_version.txt
pip install -r requirements.txt 2>&1 | tail -5
echo "COMFY_REQ_DONE"
python3 -c "import torch; print(torch.__version__, torch.cuda.is_available())"
ls comfy/
echo "INSTALL_COMFY_DONE"
