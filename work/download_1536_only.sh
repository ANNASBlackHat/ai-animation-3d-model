#!/bin/bash
set -x
cd /content/ComfyUI/models
dl() { mkdir -p "$(dirname "$2")"; wget -q -O "$2" "$1"; ls -lh "$2"; }
dl "https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors" "background_removal/birefnet.safetensors"
dl "https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/clip_vision/dino_v3_vit_h_bf16.safetensors" "clip_vision/dino_v3_vit_h_bf16.safetensors"
dl "https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/diffusion_models/direct3d_v3_1024_int8_convrot.safetensors" "diffusion_models/direct3d_v3_1024_int8_convrot.safetensors"
dl "https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/diffusion_models/direct3d_v3_1536_int8_convrot.safetensors" "diffusion_models/direct3d_v3_1536_int8_convrot.safetensors"
echo "DOWNLOAD1536_DONE"
