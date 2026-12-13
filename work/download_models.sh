#!/bin/bash
set -x
cd /content/ComfyUI/models
dl() {  # url dest
  mkdir -p "$(dirname "$2")"
  if [ ! -s "$2" ]; then wget -q --show-progress -O "$2" "$1"; fi
  ls -lh "$2"
}
dl "https://huggingface.co/Comfy-Org/TRELLIS.2/resolve/main/diffusion_models/trellis_2_int8_convrot.safetensors" "diffusion_models/trellis_2_int8_convrot.safetensors"
dl "https://huggingface.co/Comfy-Org/TRELLIS.2/resolve/main/vae/trellis_2_shape_vae_bf16.safetensors" "vae/trellis_2_shape_vae_bf16.safetensors"
dl "https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/clip_vision/dino_v3_L_naf_fp32.safetensors" "clip_vision/dino_v3_L_naf_fp32.safetensors"
dl "https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors" "background_removal/birefnet.safetensors"
echo "STAGE1_DOWNLOADS_DONE"
dl "https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/diffusion_models/direct3d_v3_512_int8_convrot.safetensors" "diffusion_models/direct3d_v3_512_int8_convrot.safetensors"
dl "https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/diffusion_models/direct3d_v3_1024_int8_convrot.safetensors" "diffusion_models/direct3d_v3_1024_int8_convrot.safetensors"
dl "https://huggingface.co/Comfy-Org/Direct3D-v3/resolve/main/clip_vision/dino_v3_vit_h_bf16.safetensors" "clip_vision/dino_v3_vit_h_bf16.safetensors"
echo "ALL_DOWNLOADS_DONE"
du -sh /content/ComfyUI/models
