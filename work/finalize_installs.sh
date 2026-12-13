#!/bin/bash
set -x
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
export TORCH_CUDA_ARCH_LIST="7.5"
export MAX_JOBS=4
nvcc --version
# SF3D texture_baker
cd /content/stable-fast-3d
export CPPFLAGS="-include utility"
export USE_CUDA=1
/content/venvs/sf3d/bin/python -m pip install -vv --no-build-isolation ./texture_baker
echo "TEXTURE_BAKER2_RC=$?"
/content/venvs/sf3d/bin/python -c "import texture_baker._C, uv_unwrapper._C; print('SF3D EXT OK')"
echo "SF3D_EXT_DONE"
# InstantMesh requirements minus nvdiffrast
unset CPPFLAGS
cd /content/InstantMesh
grep -v nvdiffrast requirements.txt > /tmp/req_im.txt
/content/venvs/im/bin/python -m pip install -r /tmp/req_im.txt
echo "IM_REQ2_DONE rc=$?"
/content/venvs/im/bin/python -m pip install "numpy==1.26.4"
/content/venvs/im/bin/python -m pip install -vv --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast/"
echo "NVDIFFRAST_DONE rc=$?"
/content/venvs/im/bin/python -c "import torch, xformers, diffusers, nvdiffrast.torch, numpy; print('IM imports ok', torch.__version__, xformers.__version__, diffusers.__version__, numpy.__version__)"
echo "FINALIZE_DONE"
