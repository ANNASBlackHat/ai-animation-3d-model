{
  "nbformat": 4,
  "nbformat_minor": 5,
  "metadata": {
    "jupytext": {
      "notebook_metadata_filter": "-all",
      "cell_metadata_filter": "-all",
      "text_representation": {
        "extension": ".py",
        "format_name": "light"
      }
    },
    "kernelspec": {
      "name": "python3",
      "language": "python",
      "display_name": "Python 3 (ipykernel)"
    }
  },
  "cells": [
    {
      "id": "2c5b0774",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "import nodes\nimport folder_paths\nimport os\nimport uuid",
      "outputs": []
    },
    {
      "id": "4b07a18a",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "from typing_extensions import override\nfrom comfy_api.latest import IO, UI, ComfyExtension, InputImpl, Types",
      "outputs": []
    },
    {
      "id": "65095f6a",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "from pathlib import Path",
      "outputs": []
    },
    {
      "id": "fca54300",
      "cell_type": "code",
      "metadata": {
        "lines_to_next_cell": 1
      },
      "execution_count": null,
      "source": "def normalize_path(path):\n    return path.replace('\\\\', '/')",
      "outputs": []
    },
    {
      "id": "3f33d800",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Load3D(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        input_dir = os.path.join(folder_paths.get_input_directory(), \"3d\")\n\n        os.makedirs(input_dir, exist_ok=True)\n\n        input_path = Path(input_dir)\n        base_path = Path(folder_paths.get_input_directory())\n\n        files = [\n            normalize_path(str(file_path.relative_to(base_path)))\n            for file_path in input_path.rglob(\"*\")\n            if file_path.suffix.lower() in {'.gltf', '.glb', '.obj', '.fbx', '.stl', '.spz', '.splat', '.ply', '.ksplat'}\n        ]\n        return IO.Schema(\n            node_id=\"Load3D\",\n            display_name=\"Load 3D & Animation\",\n            category=\"3d\",\n            essentials_category=\"Basics\",\n            is_experimental=True,\n            inputs=[\n                IO.Combo.Input(\"model_file\", options=[\"none\"] + sorted(files), upload=IO.UploadType.model),\n                IO.Load3D.Input(\"image\"),\n                IO.Int.Input(\"width\", default=1024, min=1, max=4096, step=1),\n                IO.Int.Input(\"height\", default=1024, min=1, max=4096, step=1),\n            ],\n            outputs=[\n                IO.Image.Output(display_name=\"image\"),\n                IO.Mask.Output(display_name=\"mask\"),\n                IO.String.Output(display_name=\"mesh_path\"),\n                IO.Image.Output(display_name=\"normal\"),\n                IO.Load3DCamera.Output(display_name=\"camera_info\"),\n                IO.Video.Output(display_name=\"recording_video\"),\n                IO.File3DAny.Output(display_name=\"model_3d\"),\n                IO.Load3DModelInfo.Output(display_name=\"model_3d_info\"),\n            ],\n        )\n\n    @classmethod\n    def validate_inputs(cls, model_file, **kwargs) -> bool | str:\n        if not model_file or model_file == \"none\":\n            return True\n        if not folder_paths.exists_annotated_filepath(model_file):\n            return f\"Invalid 3D model file: {model_file}\"\n        return True\n\n    @classmethod\n    def execute(cls, model_file, image, **kwargs) -> IO.NodeOutput:\n        load_image_node = nodes.LoadImage()\n        output_image, ignore_mask = load_image_node.load_image(image=image['image'])\n        ignore_image, output_mask = load_image_node.load_image(image=image['mask'])\n        normal_image, ignore_mask2 = load_image_node.load_image(image=image['normal'])\n\n        video = None\n\n        if image['recording'] != \"\":\n            recording_video_path = folder_paths.get_annotated_filepath(image['recording'])\n\n            video = InputImpl.VideoFromFile(recording_video_path)\n\n        file_3d = None\n        mesh_path = \"\"\n        if model_file and model_file != \"none\":\n            file_3d = Types.File3D(folder_paths.get_annotated_filepath(model_file))\n            mesh_path = model_file\n        model_3d_info = image.get('model_3d_info', [])\n        return IO.NodeOutput(output_image, output_mask, mesh_path, normal_image, image['camera_info'], video, file_3d, model_3d_info)\n\n    process = execute  # TODO: remove",
      "outputs": []
    },
    {
      "id": "c6b13451",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Preview3D(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        return IO.Schema(\n            node_id=\"Preview3D\",\n            display_name=\"Preview 3D & Animation (DEPRECATED)\",\n            category=\"3d\",\n            description=\"Preview a 3D model file without saving it to the ComfyUI output directory.\",\n            is_experimental=True,\n            is_output_node=True,\n            is_deprecated=True, # This node is superseded by the Preview 3D (Advanced) node\n            inputs=[\n                IO.MultiType.Input(\n                    IO.String.Input(\"model_file\", default=\"\", multiline=False),\n                    types=[\n                        IO.File3DGLB,\n                        IO.File3DGLTF,\n                        IO.File3DFBX,\n                        IO.File3DOBJ,\n                        IO.File3DSTL,\n                        IO.File3DUSDZ,\n                        IO.File3DAny,\n                    ],\n                    tooltip=\"3D model file or path string\",\n                ),\n                IO.Load3DCamera.Input(\"camera_info\", optional=True, advanced=True),\n                IO.Image.Input(\"bg_image\", optional=True, advanced=True),\n            ],\n            outputs=[],\n        )\n\n    @classmethod\n    def execute(cls, model_file: str | Types.File3D, **kwargs) -> IO.NodeOutput:\n        if isinstance(model_file, Types.File3D):\n            filename = f\"preview3d_{uuid.uuid4().hex}.{model_file.format}\"\n            model_file.save_to(os.path.join(folder_paths.get_output_directory(), filename))\n        else:\n            filename = model_file\n        camera_info = kwargs.get(\"camera_info\", None)\n        bg_image = kwargs.get(\"bg_image\", None)\n        return IO.NodeOutput(ui=UI.PreviewUI3D(filename, camera_info, bg_image=bg_image))\n\n    process = execute  # TODO: remove",
      "outputs": []
    },
    {
      "id": "d431845c",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Preview3DAdvanced(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        return IO.Schema(\n            node_id=\"Preview3DAdvanced\",\n            display_name=\"Preview 3D (Advanced)\",\n            search_aliases=[\"preview\", \"preview 3d\", \"3d viewer\", \"view mesh\", \"frame 3d\", \"3d camera output\"],\n            category=\"3d\",\n            description=\"Preview a 3D model file without saving it to the ComfyUI output directory.\",\n            is_experimental=True,\n            is_output_node=True,\n            inputs=[\n                IO.MultiType.Input(\n                    \"model_3d\",\n                    types=[\n                        IO.File3DGLB,\n                        IO.File3DGLTF,\n                        IO.File3DFBX,\n                        IO.File3DOBJ,\n                        IO.File3DSTL,\n                        IO.File3DUSDZ,\n                        IO.File3DAny,\n                    ],\n                    tooltip=\"3D model file from an upstream 3D node.\",\n                ),\n                IO.Load3DModelInfo.Input(\"model_3d_info\", optional=True, advanced=True),\n                IO.Load3D.Input(\"viewport_state\"),\n                IO.Load3DCamera.Input(\"camera_info\", optional=True, advanced=True, tooltip=\"Viewport camera information: position, look-at target, zoom, and type.\"),\n                IO.Int.Input(\"width\", default=1024, min=1, max=4096, step=1, tooltip=\"Render width of the viewport in pixels.\"),\n                IO.Int.Input(\"height\", default=1024, min=1, max=4096, step=1, tooltip=\"Render height of the viewport in pixels.\"),\n            ],\n            outputs=[\n                IO.File3DAny.Output(display_name=\"model_3d\", tooltip=\"3D model file (glb/obj/stl/etc.) from an upstream 3D node.\"),\n                IO.Load3DModelInfo.Output(display_name=\"model_3d_info\", tooltip=\"Placement of each model in the scene: position, rotation, and scale (Y-up world space).\"),\n                IO.Load3DCamera.Output(display_name=\"camera_info\", tooltip=\"Viewport camera information: position, look-at target, zoom, and type.\"),\n                IO.Int.Output(display_name=\"width\", tooltip=\"Render width of the viewport in pixels.\"),\n                IO.Int.Output(display_name=\"height\", tooltip=\"Render height of the viewport in pixels.\"),\n            ],\n        )\n\n    @classmethod\n    def execute(cls, model_3d: Types.File3D, viewport_state, width: int, height: int, **kwargs) -> IO.NodeOutput:\n        filename = f\"preview3d_advanced_{uuid.uuid4().hex}.{model_3d.format}\"\n        model_3d.save_to(os.path.join(folder_paths.get_temp_directory(), filename))\n\n        viewport_state = viewport_state if isinstance(viewport_state, dict) else {}\n        camera_info_input = kwargs.get(\"camera_info\", None)\n        camera_info = camera_info_input if camera_info_input is not None else viewport_state.get('camera_info')\n        model_3d_info_input = kwargs.get(\"model_3d_info\", None)\n        model_3d_info = model_3d_info_input if model_3d_info_input is not None else viewport_state.get('model_3d_info', [])\n        return IO.NodeOutput(\n            model_3d,\n            model_3d_info,\n            camera_info,\n            width,\n            height,\n            ui=UI.Saved3DModels([UI.SavedResult(filename, \"\", IO.FolderType.temp)], camera_info, model_3d_info),\n        )",
      "outputs": []
    },
    {
      "id": "8fbd0e4b",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class PreviewGaussianSplat(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        return IO.Schema(\n            node_id=\"PreviewGaussianSplat\",\n            display_name=\"Preview Splat\",\n            category=\"3d\",\n            description=\"Preview a gaussian splat 3D file without saving it to the ComfyUI output directory.\",\n            is_experimental=True,\n            is_output_node=True,\n            search_aliases=[\n                \"preview\",\n                \"preview splat\",\n                \"preview gaussian\",\n                \"preview gaussian splat\",\n                \"preview 3dgs\",\n                \"preview ply\",\n                \"preview spz\",\n                \"preview ksplat\",\n                \"view splat\",\n                \"view gaussian\",\n                \"view gaussian splat\",\n                \"view 3dgs\",\n            ],\n            inputs=[\n                IO.MultiType.Input(\n                    \"model_3d\",\n                    types=[\n                        IO.File3DSplatAny,\n                        IO.File3DPLY,\n                        IO.File3DSPLAT,\n                        IO.File3DSPZ,\n                        IO.File3DKSPLAT,\n                    ],\n                    tooltip=\"A gaussian splat 3D file.\",\n                ),\n                IO.Load3DModelInfo.Input(\"model_3d_info\", optional=True, advanced=True),\n                IO.Load3D.Input(\"viewport_state\"),\n                IO.Load3DCamera.Input(\"camera_info\", optional=True, advanced=True),\n                IO.Int.Input(\"width\", default=1024, min=1, max=4096, step=1),\n                IO.Int.Input(\"height\", default=1024, min=1, max=4096, step=1),\n            ],\n            outputs=[\n                IO.File3DSplatAny.Output(display_name=\"model_3d\"),\n                IO.Load3DModelInfo.Output(display_name=\"model_3d_info\"),\n                IO.Load3DCamera.Output(display_name=\"camera_info\"),\n                IO.Int.Output(display_name=\"width\"),\n                IO.Int.Output(display_name=\"height\"),\n            ],\n        )\n\n    @classmethod\n    def execute(cls, model_3d: Types.File3D, viewport_state, width: int, height: int, **kwargs) -> IO.NodeOutput:\n        filename = f\"preview_splat_{uuid.uuid4().hex}.{model_3d.format}\"\n        model_3d.save_to(os.path.join(folder_paths.get_temp_directory(), filename))\n\n        viewport_state = viewport_state if isinstance(viewport_state, dict) else {}\n        camera_info_input = kwargs.get(\"camera_info\", None)\n        camera_info = camera_info_input if camera_info_input is not None else viewport_state.get('camera_info')\n        model_3d_info_input = kwargs.get(\"model_3d_info\", None)\n        model_3d_info = model_3d_info_input if model_3d_info_input is not None else viewport_state.get('model_3d_info', [])\n        return IO.NodeOutput(\n            model_3d,\n            model_3d_info,\n            camera_info,\n            width,\n            height,\n            ui=UI.Saved3DModels([UI.SavedResult(filename, \"\", IO.FolderType.temp)], camera_info, model_3d_info),\n        )",
      "outputs": []
    },
    {
      "id": "1335020f",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class PreviewPointCloud(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        return IO.Schema(\n            node_id=\"PreviewPointCloud\",\n            display_name=\"Preview Point Cloud\",\n            category=\"3d\",\n            description=\"Preview a point cloud 3D file without saving it to the ComfyUI output directory.\",\n            is_experimental=True,\n            is_output_node=True,\n            search_aliases=[\n                \"preview\",\n                \"preview point cloud\",\n                \"preview pointcloud\",\n                \"preview ply\",\n                \"view point cloud\",\n                \"view pointcloud\",\n            ],\n            inputs=[\n                IO.MultiType.Input(\n                    \"model_3d\",\n                    types=[\n                        IO.File3DPointCloudAny,\n                        IO.File3DPLY,\n                    ],\n                    tooltip=\"Point cloud file (.ply)\",\n                ),\n                IO.Load3DModelInfo.Input(\"model_3d_info\", optional=True, advanced=True),\n                IO.Load3D.Input(\"viewport_state\"),\n                IO.Load3DCamera.Input(\"camera_info\", optional=True, advanced=True),\n                IO.Int.Input(\"width\", default=1024, min=1, max=4096, step=1),\n                IO.Int.Input(\"height\", default=1024, min=1, max=4096, step=1),\n            ],\n            outputs=[\n                IO.File3DPointCloudAny.Output(display_name=\"model_3d\"),\n                IO.Load3DModelInfo.Output(display_name=\"model_3d_info\"),\n                IO.Load3DCamera.Output(display_name=\"camera_info\"),\n                IO.Int.Output(display_name=\"width\"),\n                IO.Int.Output(display_name=\"height\"),\n            ],\n        )\n\n    @classmethod\n    def execute(cls, model_3d: Types.File3D, viewport_state, width: int, height: int, **kwargs) -> IO.NodeOutput:\n        filename = f\"preview_pointcloud_{uuid.uuid4().hex}.{model_3d.format}\"\n        model_3d.save_to(os.path.join(folder_paths.get_temp_directory(), filename))\n\n        viewport_state = viewport_state if isinstance(viewport_state, dict) else {}\n        camera_info_input = kwargs.get(\"camera_info\", None)\n        camera_info = camera_info_input if camera_info_input is not None else viewport_state.get('camera_info')\n        model_3d_info_input = kwargs.get(\"model_3d_info\", None)\n        model_3d_info = model_3d_info_input if model_3d_info_input is not None else viewport_state.get('model_3d_info', [])\n        return IO.NodeOutput(\n            model_3d,\n            model_3d_info,\n            camera_info,\n            width,\n            height,\n            ui=UI.Saved3DModels([UI.SavedResult(filename, \"\", IO.FolderType.temp)], camera_info, model_3d_info),\n        )",
      "outputs": []
    },
    {
      "id": "a2a342bd",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "MESH_EXTENSIONS = {'.gltf', '.glb', '.obj', '.fbx', '.stl'}",
      "outputs": []
    },
    {
      "id": "d323c20f",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Load3DAdvanced(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        input_dir = os.path.join(folder_paths.get_input_directory(), \"3d\")\n        os.makedirs(input_dir, exist_ok=True)\n\n        input_path = Path(input_dir)\n        base_path = Path(folder_paths.get_input_directory())\n\n        files = [\n            normalize_path(str(file_path.relative_to(base_path)))\n            for file_path in input_path.rglob(\"*\")\n            if file_path.suffix.lower() in MESH_EXTENSIONS\n        ]\n        return IO.Schema(\n            node_id=\"Load3DAdvanced\",\n            display_name=\"Load 3D (Advanced)\",\n            category=\"3d\",\n            search_aliases=[\n                \"load mesh\",\n                \"load gltf\",\n                \"load glb\",\n                \"load obj\",\n                \"load fbx\",\n                \"load stl\",\n            ],\n            is_experimental=True,\n            inputs=[\n                IO.Combo.Input(\"model_file\", options=[\"none\"] + sorted(files), upload=IO.UploadType.model),\n                IO.Load3D.Input(\"viewport_state\"),\n                IO.Int.Input(\"width\", default=1024, min=1, max=4096, step=1, tooltip=\"Render width of the viewport in pixels.\"),\n                IO.Int.Input(\"height\", default=1024, min=1, max=4096, step=1, tooltip=\"Render height of the viewport in pixels.\"),\n            ],\n            outputs=[\n                IO.File3DAny.Output(display_name=\"model_3d\", tooltip=\"Loaded 3D model file (glb/obj/stl/etc.).\"),\n                IO.Load3DModelInfo.Output(display_name=\"model_3d_info\", tooltip=\"Placement of each model in the scene: position, rotation, and scale (Y-up world space).\"),\n                IO.Load3DCamera.Output(display_name=\"camera_info\", tooltip=\"Viewport camera information: position, look-at target, zoom, and type.\"),\n                IO.Int.Output(display_name=\"width\", tooltip=\"Render width of the viewport in pixels.\"),\n                IO.Int.Output(display_name=\"height\", tooltip=\"Render height of the viewport in pixels.\"),\n            ],\n        )\n\n    @classmethod\n    def validate_inputs(cls, model_file, **kwargs) -> bool | str:\n        if not model_file or model_file == \"none\":\n            return True\n        if not folder_paths.exists_annotated_filepath(model_file):\n            return f\"Invalid 3D model file: {model_file}\"\n        return True\n\n    @classmethod\n    def execute(cls, model_file, viewport_state, width: int, height: int, **kwargs) -> IO.NodeOutput:\n        file_3d = None\n        if model_file and model_file != \"none\":\n            file_3d = Types.File3D(folder_paths.get_annotated_filepath(model_file))\n        viewport_state = viewport_state if isinstance(viewport_state, dict) else {}\n        model_3d_info = viewport_state.get('model_3d_info', [])\n        return IO.NodeOutput(file_3d, model_3d_info, viewport_state.get('camera_info'), width, height)",
      "outputs": []
    },
    {
      "id": "c9d55d91",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Load3DExtension(ComfyExtension):\n    @override\n    async def get_node_list(self) -> list[type[IO.ComfyNode]]:\n        return [\n            Load3D,\n            Load3DAdvanced,\n            Preview3D,\n            Preview3DAdvanced,\n            PreviewGaussianSplat,\n            PreviewPointCloud,\n        ]",
      "outputs": []
    },
    {
      "id": "95b380a8",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "async def comfy_entrypoint() -> Load3DExtension:\n    return Load3DExtension()",
      "outputs": []
    }
  ]
}