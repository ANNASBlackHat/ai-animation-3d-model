import json, uuid

def build(image_name="Maya_square.png", seed=42, filename_prefix="3d/coarse_trellis2_Maya"):
    p = {}
    p["1"] = {"class_type": "LoadImage", "inputs": {"image": image_name}}
    p["2"] = {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": "birefnet.safetensors"}}
    p["3"] = {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["2", 0], "image": ["1", 0]}}
    p["4"] = {"class_type": "ImageCropToMask", "inputs": {"images": ["1", 0], "masks": ["3", 0],
        "width": 1024, "height": 1024, "pad_factor": 1.1, "grow_mask": 0, "background": "#000000"}}
    p["5"] = {"class_type": "CLIPVisionLoader", "inputs": {"clip_name": "dino_v3_L_naf_fp32.safetensors"}}
    p["6"] = {"class_type": "Trellis2Conditioning", "inputs": {"clip_vision_model": ["5", 0], "image": ["4", 0]}}
    p["7"] = {"class_type": "UNETLoader", "inputs": {"unet_name": "trellis_2_int8_convrot.safetensors", "weight_dtype": "default"}}
    p["8"] = {"class_type": "CFGOverride", "inputs": {"model": ["7", 0], "cfg": 1.0, "start_percent": 0.667, "end_percent": 1.0}}
    p["9"] = {"class_type": "RescaleCFG", "inputs": {"model": ["8", 0], "multiplier": 0.7}}
    p["10"] = {"class_type": "ModelSamplingSD3", "inputs": {"model": ["9", 0], "shift": 5.0}}
    p["11"] = {"class_type": "EmptyTrellis2LatentStructure", "inputs": {"batch_size": 1}}
    p["12"] = {"class_type": "KSampler", "inputs": {"seed": seed, "steps": 12, "cfg": 7.5, "sampler_name": "euler",
        "scheduler": "normal", "denoise": 1.0, "model": ["10", 0], "positive": ["6", 0], "negative": ["6", 1], "latent_image": ["11", 0]}}
    p["13"] = {"class_type": "VAELoader", "inputs": {"vae_name": "trellis_2_shape_vae_bf16.safetensors"}}
    p["14"] = {"class_type": "VaeDecodeStructureTrellis2", "inputs": {"samples": ["12", 0], "vae": ["13", 0], "resolution": "32"}}
    p["15"] = {"class_type": "Trellis2ShapeStage", "inputs": {"positive": ["6", 0], "negative": ["6", 1], "voxel": ["14", 0]}}
    p["16"] = {"class_type": "CFGOverride", "inputs": {"model": ["7", 0], "cfg": 1.0, "start_percent": 0.769, "end_percent": 1.0}}
    p["17"] = {"class_type": "RescaleCFG", "inputs": {"model": ["16", 0], "multiplier": 0.5}}
    p["18"] = {"class_type": "KSampler", "inputs": {"seed": seed, "steps": 20, "cfg": 7.5, "sampler_name": "euler",
        "scheduler": "normal", "denoise": 1.0, "model": ["17", 0], "positive": ["15", 0], "negative": ["15", 1], "latent_image": ["15", 2]}}
    p["19"] = {"class_type": "VaeDecodeShapeTrellis", "inputs": {"samples": ["18", 0], "vae": ["13", 0]}}
    p["20"] = {"class_type": "MeshToFile3D", "inputs": {"mesh": ["19", 0]}}
    p["21"] = {"class_type": "SaveGLB", "inputs": {"mesh": ["20", 0], "filename_prefix": filename_prefix}}
    return {"prompt": p, "client_id": str(uuid.uuid4())}
