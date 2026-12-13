#!/bin/bash
set -x
cd /content/stable-fast-3d
export TORCH_CUDA_ARCH_LIST="7.5"
export CPPFLAGS="-include utility"
export USE_CUDA=1
VENV=/content/venvs/sf3d
uv pip install --python $VENV/bin/python pip "setuptools==69.5.1" wheel ninja
$VENV/bin/python -m pip --version
grep -v -E 'texture_baker|uv_unwrapper' requirements.txt > /tmp/req_sf3d.txt
$VENV/bin/python -m pip install -r /tmp/req_sf3d.txt
echo "REQ_DONE rc=$?"
$VENV/bin/python -m pip install -vv --no-build-isolation ./texture_baker ./uv_unwrapper
echo "EXT_DONE rc=$?"
$VENV/bin/python -c "import sf3d, torch, texture_baker; print('imports ok', torch.__version__)"
echo "SF3D_INSTALL3_DONE"
