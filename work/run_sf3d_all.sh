#!/bin/bash
set -x
export CUDA_HOME=/usr/local/cuda-12.1
export PATH="$CUDA_HOME/bin:$PATH"
export MPLBACKEND=Agg
cd /content/stable-fast-3d
for name in Troy Albert-Einstein Specialist; do
  start=$(date +%s)
  /content/venvs/sf3d/bin/python run.py "/content/${name}_square.png" \
    --pretrained-model /content/ckpts/sf3d \
    --output-dir "/content/output_sf3d_${name}" \
    --texture-resolution 1024 \
    --remesh_option triangle \
    --target_vertex_count 30000
  rc=$?
  end=$(date +%s)
  echo "SF3D_${name}_RC=$rc WALL_SECONDS=$((end-start))"
  find "/content/output_sf3d_${name}" -type f -exec ls -lh {} \; 2>/dev/null
done
echo "RUN_SF3D_ALL_DONE"
