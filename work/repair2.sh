#!/bin/bash
set -x
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
export TORCH_CUDA_ARCH_LIST="7.5"
export MAX_JOBS=4
export CC=gcc-12 CXX=g++-12 CUDAHOSTCXX=g++-12
# SF3D uv_unwrapper
cd /content/stable-fast-3d
export CPPFLAGS="-include utility"
export USE_CUDA=1
/content/venvs/sf3d/bin/python -m pip install -vv --no-build-isolation --no-deps ./uv_unwrapper
echo "UV_RC=$?"
/content/venvs/sf3d/bin/python -c "import uv_unwrapper._C, texture_baker._C; from sf3d.system import SF3D; print('SF3D ALL OK')"
echo "SF3D_REPAIR2_DONE"
# IM setuptools for pkg_resources, then nvdiffrast
unset CPPFLAGS USE_CUDA
VENV=/content/venvs/im
uv pip install --python $VENV/bin/python "setuptools==69.5.1"
$VENV/bin/python -c "import pkg_resources, pytorch_lightning; print('pl ok', pytorch_lightning.__version__)"
cd /content/InstantMesh
$VENV/bin/python -m pip install -vv --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast/"
echo "NVDIFF2_RC=$?"
$VENV/bin/python -c "import torch, xformers, diffusers, pytorch_lightning, nvdiffrast.torch, numpy, rembg; from pytorch_lightning import seed_everything; print('IM ALL OK', torch.__version__, numpy.__version__)"
echo "REPAIR2_DONE"
