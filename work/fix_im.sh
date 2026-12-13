#!/bin/bash
set -x
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
export TORCH_CUDA_ARCH_LIST="7.5"
export MAX_JOBS=4
nvcc --version
VENV=/content/venvs/im
cd /content/InstantMesh
grep -v nvdiffrast requirements.txt > /tmp/req_im.txt
$VENV/bin/python -m pip install -r /tmp/req_im.txt
echo "IM_REQ2_DONE rc=$?"
$VENV/bin/python -m pip install "numpy==1.26.4"
$VENV/bin/python -m pip install -vv --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast/"
echo "NVDIFFRAST_DONE rc=$?"
$VENV/bin/python -c "import torch, xformers, diffusers, nvdiffrast.torch, numpy; print('IM imports ok', torch.__version__, xformers.__version__, diffusers.__version__, numpy.__version__)"
echo "FIX_IM_DONE"
