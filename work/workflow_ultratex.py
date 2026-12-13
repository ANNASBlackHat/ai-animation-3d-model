import uuid

def build(image_name="Maya_square.png", mesh_file="3d/refined1024_100k.glb",
          view_resolution=1024, view_count="6", steps=4, texture_size="2048",
          atlas_size=2048, seed=0, prefix="3d/ultratex100k_Maya"):
    p = {}
    p["53"] = {"class_type": "UTXLoadMeshV2", "inputs": {"mesh_file": mesh_file, "file_path": "", "copy_uvs": False}}
    p["44"] = {"class_type": "UTXUnwrapMeshUVV25", "inputs": {"mesh": ["53", 0], "atlas_size": atlas_size, "uv_mode": "xatlas", "padding": 16}}
    p["3"] = {"class_type": "LoadImage", "inputs": {"image": image_name}}
    p["30"] = {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": "birefnet.safetensors"}}
    p["31"] = {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["30", 0], "image": ["3", 0]}}
    p["45"] = {"class_type": "UTXPrepareTextureV25", "inputs": {
        "mesh": ["44", 0], "reference": ["3", 0], "mask": ["31", 0],
        "alignment": "center", "mask_polarity": "foreground", "normal_mode": "auto_smooth",
        "normal_view_resolution": 1024, "camera_fit": "custom",
        "image_margin_percent": 0.0, "image_padding_pixels": 0, "reference_zoom": 1.0}}
    p["5"] = {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "flux-2-klein-base-9b-Q4_0.gguf"}}
    p["6"] = {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}}
    p["7"] = {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": "Qwen3-8B-Q6_K.gguf", "type": "flux2"}}
    p["8"] = {"class_type": "UTXTextEncode", "inputs": {"clip": ["7", 0], "text": ""}}
    p["47"] = {"class_type": "UTXTextEncode", "inputs": {"clip": ["7", 0], "text": ""}}
    p["9"] = {"class_type": "UTXGenerateTextureViewsV23", "inputs": {
        "source": ["45", 0], "model": ["5", 0], "vae": ["6", 0],
        "positive": ["8", 0], "negative": ["47", 0],
        "lora_name": "ultratex_flux2.safetensors", "lora_strength": 1.0,
        "decoder_name": "ultratex_flux2_decoder.pt", "task": "albedo",
        "view_resolution": view_resolution, "view_count": int(view_count),
        "seed": seed, "steps": steps, "guidance": 4.0, "denoise": 1.0,
        "sparse_retention": 0.2, "extra_angle_mode": "guided", "extra_denoise": 1.0,
        "extra_steps": 4, "tiled_decode": True}}
    p["49"] = {"class_type": "UTXFastSurfaceTextureBaker", "inputs": {
        "albedo_setup": ["9", 3], "albedo_views": ["9", 0],
        "texture_size": int(texture_size), "completion": "surface_fill",
        "upscale_mode": "fast_detail", "device": "auto"}}
    p["13"] = {"class_type": "SaveGLB", "inputs": {"mesh": ["49", 0], "filename_prefix": prefix}}
    return {"prompt": p, "client_id": str(uuid.uuid4())}
