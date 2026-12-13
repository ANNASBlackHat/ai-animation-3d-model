#!/bin/bash
set -x
mkdir -p /content/ckpts/sf3d
cd /content/ckpts/sf3d
wget -q --show-progress -O model.safetensors "https://huggingface.co/patrickbdevaney/stable-fast-3d/resolve/main/model.safetensors" || curl -L -o model.safetensors "https://huggingface.co/patrickbdevaney/stable-fast-3d/resolve/main/model.safetensors"
wget -q -O config.yaml "https://huggingface.co/patrickbdevaney/stable-fast-3d/resolve/main/config.yaml" || curl -L -o config.yaml "https://huggingface.co/patrickbdevaney/stable-fast-3d/resolve/main/config.yaml"
ls -lh
echo "WEIGHTS_DONE"
