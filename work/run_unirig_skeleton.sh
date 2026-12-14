#!/bin/bash
set -x
cd /content/UniRig
# T4 (SM75) has no FlashAttention kernels: switch encoder + OPT attention to SDPA-safe paths.
sed -i 's/flash: True/flash: False/g' configs/model/unirig_ar_350m_1024_81920_float32.yaml configs/model/unirig_skin.yaml
sed -i 's/_attn_implementation: flash_attention_2/_attn_implementation: sdpa/g' configs/model/unirig_ar_350m_1024_81920_float32.yaml
grep -rn "flash" configs/model/unirig_ar_350m_1024_81920_float32.yaml configs/model/unirig_skin.yaml
mkdir -p results input
cp /content/Maya_ultratex25.glb input/Maya.glb
source /content/venvs/unirig/bin/activate
export MPLBACKEND=Agg
start=$(date +%s)
bash launch/inference/generate_skeleton.sh --input input/Maya.glb --output results/Maya_skeleton.fbx --seed 42
rc=$?
end=$(date +%s)
echo "SKELETON_RC=$rc WALL=$((end-start))"
ls -lh results/ input/ tmp/ 2>/dev/null | head -n 40
echo "SKELETON_DONE"
