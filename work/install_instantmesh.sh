#!/bin/bash
set -x
cd /content
export TORCH_CUDA_ARCH_LIST="7.5"
source /content/venvs/sf3d/bin/activate || true
uv python install 3.10
if [ ! -d /content/venvs/im ]; then
  uv venv --python 3.10 /content/venvs/im
fi
source /content/venvs/im/bin/activate
pip install -U "setuptools==69.5.1" wheel ninja uv
uv pip install --python /content/venvs/im/bin/python torch==2.1.0 torchvision==0.16.0 torchaudio==2.1.0 --index-url https://download.pytorch.org/whl/cu121
uv pip install --python /content/venvs/im/bin/python xformers==0.0.22.post7 --index-url https://download.pytorch.org/whl/cu121 || pip install xformers==0.0.22.post7
cd /content/InstantMesh
pip install -r requirements.txt
echo "IM_INSTALL_DONE"
python -c "import torch, xformers; print(torch.__version__, xformers.__version__, torch.cuda.is_available())"
