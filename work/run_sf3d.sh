#!/bin/bash
set -x
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
export MPLBACKEND=Agg
cd /content/stable-fast-3d
start=$(date +%s)
/content/venvs/sf3d/bin/python run.py /content/Maya_square.png \
  --pretrained-model /content/ckpts/sf3d \
  --output-dir /content/output_sf3d \
  --texture-resolution 1024 \
  --remesh_option triangle \
  --target_vertex_count 30000
rc=$?
end=$(date +%s)
echo "SF3D_RC=$rc WALL_SECONDS=$((end-start))"
find /content/output_sf3d -type f -exec ls -lh {} \;
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
echo "RUN_SF3D_DONE"
