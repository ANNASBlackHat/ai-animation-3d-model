#!/bin/bash
set -x
apt-get update -qq && apt-get install -y -qq gcc-12 g++-12 2>&1 | tail -3
gcc-12 --version | head -1
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
export TORCH_CUDA_ARCH_LIST="7.5"
export MAX_JOBS=4
export CC=gcc-12 CXX=g++-12 CUDAHOSTCXX=g++-12
# --- SF3D texture_baker ---
cd /content/stable-fast-3d
export CPPFLAGS="-include utility"
export USE_CUDA=1
/content/venvs/sf3d/bin/python -m pip install -vv --no-build-isolation --force-reinstall --no-deps ./texture_baker
echo "TB_RC=$?"
/content/venvs/sf3d/bin/python -c "import texture_baker._C, uv_unwrapper._C, torch; print('SF3D EXT OK', torch.cuda.is_available())"
echo "SF3D_REPAIR_DONE"
# --- InstantMesh venv restore era pins ---
unset CPPFLAGS USE_CUDA
VENV=/content/venvs/im
uv pip install --python $VENV/bin/python --force-reinstall torch==2.1.0 torchvision==0.16.0 torchaudio==2.1.0 --index-url https://download.pytorch.org/whl/cu121
uv pip install --python $VENV/bin/python --force-reinstall xformers==0.0.22.post7 --index-url https://download.pytorch.org/whl/cu121
echo "IM_TORCH_RESTORE_DONE"
$VENV/bin/python -m pip install "huggingface_hub==0.17.3" "accelerate==0.21.0" "numpy==1.26.4" "bitsandbytes==0.41.1" "torchmetrics==1.1.0"
echo "IM_PINS_DONE rc=$?"
cd /content/InstantMesh
$VENV/bin/python -m pip install -vv --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast/"
echo "NVDIFF_RC=$?"
$VENV/bin/python -c "import torch, xformers, diffusers, pytorch_lightning, nvdiffrast.torch, numpy, rembg; print('IM imports ok', torch.__version__, xformers.__version__, diffusers.__version__, numpy.__version__)"
echo "REPAIR_ALL_DONE"
