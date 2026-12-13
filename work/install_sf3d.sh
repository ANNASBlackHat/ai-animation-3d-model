#!/bin/bash
set -x
cd /content
export TORCH_CUDA_ARCH_LIST="7.5"
# uv for managing py310
pip install -q uv 2>&1 | tail -5
uv python install 3.10 2>&1 | tail -5
mkdir -p /content/venvs /content/ckpts/sf3d
if [ ! -d /content/venvs/sf3d ]; then
  uv venv --python 3.10 /content/venvs/sf3d
fi
source /content/venvs/sf3d/bin/activate
pip install -U "setuptools==69.5.1" wheel ninja uv
uv pip install --python /content/venvs/sf3d/bin/python torch==2.4.0 torchvision==0.19.0 --index-url https://download.pytorch.org/whl/cu121
cd /content/stable-fast-3d
pip install -r requirements.txt
echo "SF3D_INSTALL_DONE"
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
ls -lh /content/ckpts/sf3d/
