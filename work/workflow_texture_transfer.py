import uuid

def build(image_name="Maya_square.png", refined_file="3d/refined1024_100k.glb",
          seed=42, texture_size=2048,
          prefix_painted="3d/painted100k_Maya", prefix_textured="3d/textured100k_Maya"):
    p = {}
    # --- image / conditioning (template-identical) ---
    p["1"] = {"class_type": "LoadImage", "inputs": {"image": image_name}}
    p["2"] = {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": "birefnet.safetensors"}}
    p["3"] = {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["2", 0], "image": ["1", 0]}}
    p["4"] = {"class_type": "ImageCropToMask", "inputs": {"images": ["1", 0], "masks": ["3", 0],
        "width": 1024, "height": 1024, "pad_factor": 1.1, "grow_mask": 0, "background": "#000000"}}
    p["5"] = {"class_type": "CLIPVisionLoader", "inputs": {"clip_name": "dino_v3_L_naf_fp32.safetensors"}}
    p["6"] = {"class_type": "Trellis2Conditioning", "inputs": {"clip_vision_model": ["5", 0], "image": ["4", 0]}}
    p["7"] = {"class_type": "UNETLoader", "inputs": {"unet_name": "trellis_2_int8_convrot.safetensors", "weight_dtype": "default"}}
    # --- structure sampler ---
    p["8"] = {"class_type": "CFGOverride", "inputs": {"model": ["7", 0], "cfg": 1.0, "start_percent": 0.667, "end_percent": 1.0}}
    p["9"] = {"class_type": "RescaleCFG", "inputs": {"model": ["8", 0], "multiplier": 0.7}}
    p["10"] = {"class_type": "ModelSamplingSD3", "inputs": {"model": ["9", 0], "shift": 5.0}}
    p["11"] = {"class_type": "EmptyTrellis2LatentStructure", "inputs": {"batch_size": 1}}
    p["12"] = {"class_type": "KSampler", "inputs": {"seed": seed, "steps": 12, "cfg": 7.5, "sampler_name": "euler",
        "scheduler": "normal", "denoise": 1.0, "model": ["10", 0], "positive": ["6", 0], "negative": ["6", 1], "latent_image": ["11", 0]}}
    p["13"] = {"class_type": "VAELoader", "inputs": {"vae_name": "trellis_2_shape_vae_bf16.safetensors"}}
    p["14"] = {"class_type": "VaeDecodeStructureTrellis2", "inputs": {"samples": ["12", 0], "vae": ["13", 0], "resolution": "32"}}
    # --- shape sampler ---
    p["15"] = {"class_type": "Trellis2ShapeStage", "inputs": {"positive": ["6", 0], "negative": ["6", 1], "voxel": ["14", 0]}}
    p["16"] = {"class_type": "CFGOverride", "inputs": {"model": ["7", 0], "cfg": 1.0, "start_percent": 0.769, "end_percent": 1.0}}
    p["17"] = {"class_type": "RescaleCFG", "inputs": {"model": ["16", 0], "multiplier": 0.5}}
    p["18"] = {"class_type": "KSampler", "inputs": {"seed": seed, "steps": 20, "cfg": 7.5, "sampler_name": "euler",
        "scheduler": "normal", "denoise": 1.0, "model": ["17", 0], "positive": ["15", 0], "negative": ["15", 1], "latent_image": ["15", 2]}}
    # --- texture sampler (template node 23, without 1536 upsample stage) ---
    p["19"] = {"class_type": "KSampler", "inputs": {"seed": seed, "steps": 12, "cfg": 7.5, "sampler_name": "euler",
        "scheduler": "simple", "denoise": 1.0, "model": ["17", 0], "positive": ["15", 0], "negative": ["15", 1], "latent_image": ["18", 0]}}
    p["20"] = {"class_type": "Trellis2TextureStage", "inputs": {"positive": ["15", 0], "negative": ["15", 1], "shape_latent": ["19", 0]}}
    # --- texture decode sampler (template node 12: raw UNET, cfg 1) ---
    p["21"] = {"class_type": "KSampler", "inputs": {"seed": 43, "steps": 12, "cfg": 1.0, "sampler_name": "euler",
        "scheduler": "normal", "denoise": 1.0, "model": ["7", 0], "positive": ["20", 0], "negative": ["20", 1], "latent_image": ["20", 2]}}
    # --- decodes (template: shape decode from node23-equivalent = 19) ---
    p["24"] = {"class_type": "VaeDecodeShapeTrellis", "inputs": {"samples": ["19", 0], "vae": ["13", 0]}}
    p["23"] = {"class_type": "VAELoader", "inputs": {"vae_name": "trellis_2_texture_vae_bf16.safetensors"}}
    p["25"] = {"class_type": "VaeDecodeTextureTrellis", "inputs": {"samples": ["21", 0], "vae": ["23", 0], "shape_subdivides": ["24", 1]}}
    # --- refined decimated mesh branch ---
    p["26"] = {"class_type": "Load3DAdvanced", "inputs": {"model_file": refined_file, "viewport_state": {}, "width": 1024, "height": 1024}}
    p["27"] = {"class_type": "Get3DComponents", "inputs": {"model_3d": ["26", 0]}}
    p["28"] = {"class_type": "MeshSmoothNormals", "inputs": {"mesh": ["27", 0], "crease_angle": 180.0}}
    # PaintMesh branch (vertex colors)
    p["29"] = {"class_type": "PaintMesh", "inputs": {"mesh": ["28", 0], "voxel_colors": ["25", 0]}}
    p["30"] = {"class_type": "MeshToFile3D", "inputs": {"mesh": ["29", 0]}}
    p["31"] = {"class_type": "SaveGLB", "inputs": {"mesh": ["30", 0], "filename_prefix": prefix_painted}}
    # BakeTexture branch (UV texture)
    p["32"] = {"class_type": "UnwrapMesh", "inputs": {"mesh": ["28", 0], "segmenter": "pec", "resolution": texture_size, "padding": 1, "weld_distance": 0.0002}}
    p["33"] = {"class_type": "BakeTextureFromVoxel", "inputs": {"mesh": ["32", 0], "voxel_colors": ["25", 0],
        "texture_size": texture_size, "reference_mesh": ["24", 0]}}
    p["34"] = {"class_type": "ApplyTextureToMesh", "inputs": {"mesh": ["32", 0], "base_color": ["33", 0], "metallic": ["33", 1], "roughness": ["33", 2]}}
    p["35"] = {"class_type": "MeshSmoothNormals", "inputs": {"mesh": ["34", 0], "crease_angle": 180.0}}
    p["36"] = {"class_type": "MeshToFile3D", "inputs": {"mesh": ["35", 0]}}
    p["37"] = {"class_type": "SaveGLB", "inputs": {"mesh": ["36", 0], "filename_prefix": prefix_textured}}
    return {"prompt": p, "client_id": str(uuid.uuid4())}
