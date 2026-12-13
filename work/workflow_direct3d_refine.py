import uuid

def build(image_name="Maya_square.png", coarse_file="3d/coarse_trellis2_Maya.glb",
          seed=42, steps=15, cfg=4.0, denoise=1.0,
          prefix512="3d/refined512_Maya", prefix1024="3d/refined1024_Maya"):
    p = {}
    p["1"] = {"class_type": "LoadImage", "inputs": {"image": image_name}}
    p["2"] = {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": "birefnet.safetensors"}}
    p["3"] = {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["2", 0], "image": ["1", 0]}}
    p["4"] = {"class_type": "Load3DAdvanced", "inputs": {"model_file": coarse_file, "viewport_state": {}, "width": 1024, "height": 1024}}
    p["5"] = {"class_type": "Get3DComponents", "inputs": {"model_3d": ["4", 0]}}
    p["6"] = {"class_type": "CLIPVisionLoader", "inputs": {"clip_name": "dino_v3_vit_h_bf16.safetensors"}}
    p["7"] = {"class_type": "Direct3DV3Conditioning", "inputs": {
        "clip_vision": ["6", 0], "resolution": "512", "mesh": ["5", 0],
        "front_image": ["1", 0], "front_mask": ["3", 0]}}
    p["8"] = {"class_type": "UNETLoader", "inputs": {"unet_name": "direct3d_v3_512_int8_convrot.safetensors", "weight_dtype": "default"}}
    p["9"] = {"class_type": "KSampler", "inputs": {"seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "euler",
        "scheduler": "normal", "denoise": denoise, "model": ["8", 0], "positive": ["7", 0], "negative": ["7", 1], "latent_image": ["7", 2]}}
    # 512 branch save
    p["10"] = {"class_type": "Direct3DV3Decode", "inputs": {"samples": ["9", 0]}}
    p["11"] = {"class_type": "MeshToFile3D", "inputs": {"mesh": ["10", 0]}}
    p["12"] = {"class_type": "SaveGLB", "inputs": {"mesh": ["11", 0], "filename_prefix": prefix512}}
    # 1024 cascade
    p["13"] = {"class_type": "Direct3DV3UpsampleStage", "inputs": {"positive": ["7", 0], "samples": ["9", 0], "resolution": "1024"}}
    p["14"] = {"class_type": "UNETLoader", "inputs": {"unet_name": "direct3d_v3_1024_int8_convrot.safetensors", "weight_dtype": "default"}}
    p["15"] = {"class_type": "KSampler", "inputs": {"seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "euler",
        "scheduler": "normal", "denoise": denoise, "model": ["14", 0], "positive": ["13", 0], "negative": ["13", 1], "latent_image": ["13", 2]}}
    p["16"] = {"class_type": "Direct3DV3Decode", "inputs": {"samples": ["15", 0]}}
    p["17"] = {"class_type": "MeshToFile3D", "inputs": {"mesh": ["16", 0]}}
    p["18"] = {"class_type": "SaveGLB", "inputs": {"mesh": ["17", 0], "filename_prefix": prefix1024}}
    return {"prompt": p, "client_id": str(uuid.uuid4())}
