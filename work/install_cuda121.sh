#!/bin/bash
set -x
cd /tmp
if [ ! -x /usr/local/cuda-12.1/bin/nvcc ]; then
  wget -q --show-progress https://developer.download.nvidia.com/compute/cuda/12.1.0/local_installers/cuda_12.1.0_530.30.02_linux.run -O cuda121.run
  ls -lh cuda121.run
  bash cuda121.run --silent --toolkit --toolkitpath=/usr/local/cuda-12.1 --no-opengl-libs --override
  echo "TOOLKIT_RC=$?"
fi
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
nvcc --version
echo "CUDA121_DONE"
