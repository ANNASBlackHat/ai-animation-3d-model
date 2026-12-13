#!/bin/bash
set -x
cd /content/ComfyUI/models
dl() { mkdir -p "$(dirname "$2")"; if [ ! -s "$2" ]; then wget -q -O "$2" "$1"; fi; ls -lh "$2"; }
dl "https://huggingface.co/Comfy-Org/TRELLIS.2/resolve/main/diffusion_models/trellis_2_int8_convrot.safetensors" "diffusion_models/trellis_2_int8_convrot.safetensors"
dl "https://huggingface.co/Comfy-Org/TRELLIS.2/resolve/main/vae/trellis_2_shape_vae_bf16.safetensors" "vae/trellis_2_shape_vae_bf16.safetensors"
dl "https://huggingface.co/Comfy-Org/TRELLIS.2/resolve/main/vae/trellis_2_texture_vae_bf16.safetensors" "vae/trellis_2_texture_vae_bf16.safetensors"
dl "https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/clip_vision/dino_v3_L_naf_fp32.safetensors" "clip_vision/dino_v3_L_naf_fp32.safetensors"
dl "https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors" "background_removal/birefnet.safetensors"
echo "TEXTURE_DOWNLOADS_DONE"
