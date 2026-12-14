#!/bin/bash
set -x
cd /content
pip install -q uv 2>&1 | tail -2
uv python install 3.11
if [ ! -d /content/UniRig ]; then git clone --depth 1 https://github.com/VAST-AI-Research/UniRig.git; fi
cd /content/UniRig
git log --oneline -1 > /content/unirig_version.txt 2>/dev/null || true
cat /content/unirig_version.txt 2>/dev/null || true
if [ ! -d /content/venvs/unirig ]; then uv venv --python 3.11 /content/venvs/unirig; fi
VENV=/content/venvs/unirig
uv pip install --python $VENV/bin/python pip wheel ninja
uv pip install --python $VENV/bin/python torch==2.4.0 torchvision==0.19.0 --index-url https://download.pytorch.org/whl/cu121
echo "TORCH_DONE"
uv pip install --python $VENV/bin/python spconv-cu121
echo "SPCONV_RC=$?"
uv pip install --python $VENV/bin/python torch_scatter torch_cluster -f https://data.pyg.org/whl/torch-2.4.0+cu121.html
echo "SCATTER_RC=$?"
grep -v flash_attn requirements.txt > /tmp/req_unirig.txt
cat /tmp/req_unirig.txt
$VENV/bin/python -m pip install -r /tmp/req_unirig.txt
echo "REQ_RC=$?"
$VENV/bin/python -m pip install "numpy==1.26.4"
echo "IMPORT_TEST"
$VENV/bin/python -c "import torch, spconv, torch_scatter; print('torch', torch.__version__, 'cuda', torch.cuda.is_available()); p=torch.cuda.get_device_properties(0); print(p.name, round(p.total_memory/2**30,1),'GiB')"
echo "UNIRIG_INSTALL_DONE"
grep -rn "flash_attn" src/ configs/ launch/ run.py 2>/dev/null | head -n 20
