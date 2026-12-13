#!/bin/bash
set -x
cd /content
git clone --depth 1 https://github.com/Stability-AI/stable-fast-3d.git
mkdir -p /content/ckpts/sf3d /content/venvs
# CUDA 12.1 toolkit + gcc-12 (needed for texture_baker CUDA extension)
apt-get update -qq && apt-get install -y -qq gcc-12 g++-12 2>&1 | tail -2
if [ ! -x /usr/local/cuda-12.1/bin/nvcc ]; then
  wget -q https://developer.download.nvidia.com/compute/cuda/12.1.0/local_installers/cuda_12.1.0_530.30.02_linux.run -O /tmp/cuda121.run
  bash /tmp/cuda121.run --silent --toolkit --toolkitpath=/usr/local/cuda-12.1 --no-opengl-libs --override
fi
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
nvcc --version | head -2
# weights (ungated mirror)
cd /content/ckpts/sf3d
wget -q -O model.safetensors "https://huggingface.co/patrickbdevaney/stable-fast-3d/resolve/main/model.safetensors"
wget -q -O config.yaml "https://huggingface.co/patrickbdevaney/stable-fast-3d/resolve/main/config.yaml"
ls -lh
# py310 venv + torch 2.4 cu121
pip install -q uv
uv python install 3.10
uv venv --python 3.10 /content/venvs/sf3d
VENV=/content/venvs/sf3d
uv pip install --python $VENV/bin/python pip "setuptools==69.5.1" wheel ninja
uv pip install --python $VENV/bin/python torch==2.4.0 torchvision==0.19.0 --index-url https://download.pytorch.org/whl/cu121
echo "TORCH_DONE"
cd /content/stable-fast-3d
grep -v -E 'texture_baker|uv_unwrapper' requirements.txt > /tmp/req_sf3d.txt
$VENV/bin/python -m pip install -r /tmp/req_sf3d.txt
echo "REQ_DONE"
export TORCH_CUDA_ARCH_LIST="7.5" CPPFLAGS="-include utility" USE_CUDA=1
export CC=gcc-12 CXX=g++-12 CUDAHOSTCXX=g++-12 MAX_JOBS=4
$VENV/bin/python -m pip install -vv --no-build-isolation --no-deps ./texture_baker ./uv_unwrapper
echo "EXT_RC=$?"
$VENV/bin/python -c "import texture_baker._C, uv_unwrapper._C; from sf3d.system import SF3D; print('SF3D_ALL_OK')"
echo "INSTALL_FINAL_DONE"
