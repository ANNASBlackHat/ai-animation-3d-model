#!/bin/bash
set -x
cd /content/stable-fast-3d
export TORCH_CUDA_ARCH_LIST="7.5"
export CPPFLAGS="-include utility"
export USE_CUDA=1
VENV=/content/venvs/sf3d
$VENV/bin/pip install -U "setuptools==69.5.1" wheel ninja
grep -v -E 'texture_baker|uv_unwrapper' requirements.txt > /tmp/req_sf3d.txt
cat /tmp/req_sf3d.txt
$VENV/bin/pip install -r /tmp/req_sf3d.txt
echo "REQ_DONE"
$VENV/bin/pip install -vv --no-build-isolation ./texture_baker ./uv_unwrapper
echo "EXT_DONE"
INSTDONE=$?
$VENV/bin/python -c "import sf3d, torch; print('sf3d import ok', torch.__version__)"
echo "SF3D_INSTALL2_DONE exit_ext=$INSTDONE"
