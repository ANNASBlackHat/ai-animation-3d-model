#!/bin/bash
set -x
cd /content
export TORCH_CUDA_ARCH_LIST="7.5"
export MAX_JOBS=4
VENV=/content/venvs/im
uv python install 3.10
if [ ! -d $VENV ]; then uv venv --python 3.10 $VENV; fi
uv pip install --python $VENV/bin/python pip "setuptools==69.5.1" wheel ninja "nvidia-cuda-nvcc-cu12==12.1.105" "nvidia-cuda-runtime-cu12==12.1.105"
export CUDA_HOME=$VENV/lib/python3.10/site-packages/nvidia/cuda_nvcc
export PATH="$CUDA_HOME/bin:$PATH"
nvcc --version
uv pip install --python $VENV/bin/python torch==2.1.0 torchvision==0.16.0 torchaudio==2.1.0 --index-url https://download.pytorch.org/whl/cu121
echo "TORCH_IM_DONE rc=$?"
uv pip install --python $VENV/bin/python xformers==0.0.22.post7 --index-url https://download.pytorch.org/whl/cu121
echo "XFORMERS_DONE rc=$?"
cd /content/InstantMesh
$VENV/bin/python -m pip install -r requirements.txt
echo "IM_REQ_DONE rc=$?"
$VENV/bin/python -c "import torch, xformers; print(torch.__version__, xformers.__version__, torch.cuda.is_available())"
echo "IM_INSTALL_DONE"
