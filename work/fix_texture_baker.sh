#!/bin/bash
set -x
VENV=/content/venvs/sf3d
uv pip install --python $VENV/bin/python "nvidia-cuda-nvcc-cu12==12.1.105" "nvidia-cuda-runtime-cu12==12.1.105" "nvidia-cuda-cupti-cu12==12.1.105" "nvidia-cublas-cu12==12.1.3.1"
export CUDA_HOME=$VENV/lib/python3.10/site-packages/nvidia/cuda_nvcc
ls $CUDA_HOME/bin/ 2>&1 || ls $CUDA_HOME/
export PATH="$CUDA_HOME/bin:$PATH"
nvcc --version
cd /content/stable-fast-3d
export TORCH_CUDA_ARCH_LIST="7.5"
export CPPFLAGS="-include utility"
export USE_CUDA=1
$VENV/bin/python -m pip install -vv --no-build-isolation ./texture_baker
echo "TEXTURE_BAKER_RC=$?"
$VENV/bin/python -c "import texture_baker._C; print('texture_baker._C OK')"
echo "FIX_DONE"
