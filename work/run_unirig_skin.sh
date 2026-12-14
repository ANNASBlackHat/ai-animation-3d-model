#!/bin/bash
set -x
cd /content/UniRig
source /content/venvs/unirig/bin/activate
export MPLBACKEND=Agg
start=$(date +%s)
bash launch/inference/generate_skin.sh --input results/Maya_skeleton.fbx --output results/Maya_skin.fbx --seed 42
rc=$?
end=$(date +%s)
echo "SKIN_RC=$rc WALL=$((end-start))"
ls -lh results/
echo "SKIN_DONE"
