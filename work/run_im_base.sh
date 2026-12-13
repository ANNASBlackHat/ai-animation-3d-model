#!/bin/bash
set -x
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
export TORCH_CUDA_ARCH_LIST="7.5"
export MPLBACKEND=Agg
cd /content/InstantMesh
start=$(date +%s)
PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128 /content/venvs/im/bin/python run.py \
  configs/instant-mesh-base.yaml /content/Maya_square.png \
  --output_path /content/output_im_base --export_texmap
rc=$?
end=$(date +%s)
echo "IMBASE_RC=$rc WALL_SECONDS=$((end-start))"
find /content/output_im_base -type f -exec ls -lh {} \; 2>&1 | head -n 40
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
echo "RUN_IMBASE_DONE"
