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
      "id": "a87c74ac",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "import itertools",
      "outputs": []
    },
    {
      "id": "a929258c",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "import torch\nimport torch.nn.functional as F\nfrom typing_extensions import override",
      "outputs": []
    },
    {
      "id": "747f0365",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "import comfy.model_management\nimport node_helpers\nfrom comfy.ldm.trellis2.vae import flexible_dual_grid_to_mesh\nfrom comfy_api.latest import ComfyExtension, IO, Types\nfrom comfy_extras.nodes_mesh_postprocess import _barycentric, _build_triangle_bvh, _closest_points_on_mesh_bvh\nfrom comfy_extras.nodes_save_3d import get_mesh_batch_item, pack_variable_mesh_batch",
      "outputs": []
    },
    {
      "id": "edfe47d6",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "PATCH = 8\nDINO_LAYERS = (3, 7, 15, 31)  # the reference concatenates the outputs of DINOv3 blocks 4, 8, 16 and 32\nIMAGE_SIZE = 1536  # the cutout is resized to this first, then to the stage resolution\nSURFACE_LEVEL = {512: 0.1}  # SDF level of the extracted surface per stage, 0 otherwise\nVOXEL_CHUNK = 1 << 22  # triangle/voxel candidate pairs tested at once\nMAX_EDGE = 4.0  # triangles are split until no edge is longer, in voxels\nCUBE_CORNERS = ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), (1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0))  # (x, y, z) offsets\nCUBE_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7))\n# flexible_dual_grid_to_mesh joins the four cells around the x, y and z edges running from these corners to corner 6\nOWNED_EDGES = (2, 5, 7)\nCELL_CHUNK = 1 << 20  # cells tested at once\nSDF_CHUNK = 1 << 22  # samples given their closest surface point at once\nSDF_UNIT = 2.0  # the model's SDF is the signed distance in units of 2 samples, clamped to [-1, 1], negative inside\nSTAGES = (512, 1024, 1536)\n# the views besides the front: the quarter turns about +y that bring their camera to +z (the model's turn), and their camera direction\nVIEWS = {\"left\": (1, (1.0, 0.0, 0.0)), \"back\": (2, (0.0, 0.0, -1.0)), \"right\": (3, (-1.0, 0.0, 0.0))}\nVIEW_SHARPNESS = 8  # power of the facing cosine in the view weights: views blend within about 10 degrees of the diagonals\nFRONT_FLOOR = 1e-4  # weight of the front view, so it takes the patches no view faces (tops, undersides)\nFLOAT_MAX = torch.finfo(torch.float32).max",
      "outputs": []
    },
    {
      "id": "b4169a80",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _prepare_image(image, mask):\n    \"\"\"The reference cutout [3, 1536, 1536]: the subject's bounding box on grey 127, in BGR, padded white to a square. A\n    (nearly) empty mask, such as Load Image gives for an image without alpha, counts as no mask: the whole image is the subject.\"\"\"\n    foreground = mask >= 1 / 255  # the reference's 8-bit alpha > 0\n    if foreground.float().mean() < 0.001:\n        mask = torch.ones_like(mask)\n    else:\n        rows, cols = foreground.any(1).nonzero().squeeze(1), foreground.any(0).nonzero().squeeze(1)\n        crop = slice(int(rows[0]), int(rows[-1]) + 1), slice(int(cols[0]), int(cols[-1]) + 1)\n        image, mask = image[crop], mask[crop]\n    alpha = mask.unsqueeze(-1)\n    rgb = (image[..., :3] * alpha + 127 / 255 * (1 - alpha)).flip(-1).movedim(-1, 0)\n    h, w = rgb.shape[1:]\n    side = max(h, w)\n    left, top = (side - w) // 2, (side - h) // 2\n    rgb = F.pad(rgb, (left, side - w - left, top, side - h - top), value=1.0)\n    return F.interpolate(rgb[None], size=(IMAGE_SIZE, IMAGE_SIZE), mode=\"bilinear\", antialias=True)[0]",
      "outputs": []
    },
    {
      "id": "e7347af6",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _triangle_box_overlap(v0, v1, v2):\n    \"\"\"Separating-axis test of triangles, given relative to a voxel centre, against that unit voxel.\"\"\"\n    hit = ((torch.minimum(torch.minimum(v0, v1), v2) <= 0.5) & (torch.maximum(torch.maximum(v0, v1), v2) >= -0.5)).all(1)\n    e0, e1, e2 = v1 - v0, v2 - v1, v0 - v2\n    for e in (e0, e1, e2):\n        zero = torch.zeros_like(e[:, 0])\n        for axis in (torch.stack([zero, e[:, 2], -e[:, 1]], 1), torch.stack([-e[:, 2], zero, e[:, 0]], 1), torch.stack([e[:, 1], -e[:, 0], zero], 1)):\n            p = torch.stack([(v0 * axis).sum(1), (v1 * axis).sum(1), (v2 * axis).sum(1)], 1)\n            radius = 0.5 * axis.abs().sum(1)\n            hit &= (p.min(1).values <= radius) & (p.max(1).values >= -radius)\n    normal = torch.cross(e0, e1, dim=1)\n    return hit & ((normal * v0).sum(1).abs() <= 0.5 * normal.abs().sum(1))",
      "outputs": []
    },
    {
      "id": "bc7df986",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _surface_patches(tris, resolution):\n    \"\"\"Coords [N, 3] of the 8^3 patches holding the voxels touched by the triangles [F, 3, 3], given in voxel units with\n    voxel i spanning [i, i + 1]. Each voxel also claims its +1 neighbours, so the cells it starts have all their corner samples.\"\"\"\n    # big triangles are bisected at their longest edge first, so the candidates follow the area (or a sliver's length)\n    # instead of the bounding box volume\n    device = tris.device\n    while True:\n        lengths = (tris.roll(-1, 1) - tris).norm(dim=-1)  # edge k runs from corner k to k + 1\n        longest = lengths.argmax(1)\n        big = lengths.gather(1, longest.unsqueeze(1)).squeeze(1) > MAX_EDGE\n        if not big.any():\n            break\n        corners = (longest[big].unsqueeze(1) + torch.arange(3, device=device)) % 3\n        t = tris[big].gather(1, corners.unsqueeze(2).expand(-1, -1, 3))\n        m = (t[:, 0] + t[:, 1]) / 2\n        tris = torch.cat([tris[~big], torch.stack([t[:, 0], m, t[:, 2]], 1), torch.stack([m, t[:, 1], t[:, 2]], 1)])\n    grid = resolution // PATCH\n    occupied = torch.zeros(grid ** 3, dtype=torch.bool, device=device)\n    # the overlap test is inclusive, so a voxel the triangle only touches at its upper face counts too\n    lo = (tris.amin(1).ceil() - 1).clamp(0, resolution - 1).long()\n    extent = tris.amax(1).floor().clamp(0, resolution - 1).long() - lo + 1\n    pairs = extent.prod(1)\n    ends = pairs.cumsum(0)\n    stops = torch.searchsorted(ends, torch.arange(VOXEL_CHUNK, int(ends[-1]) + VOXEL_CHUNK, VOXEL_CHUNK, device=device), right=True).tolist()\n    start = 0\n    for stop in stops:\n        if stop <= start:\n            continue\n        tri = torch.arange(start, stop, device=device).repeat_interleave(pairs[start:stop])\n        local = torch.arange(tri.shape[0], device=device) - (ends[tri] - pairs[tri] - (ends[start] - pairs[start]))\n        ext = extent[tri]\n        voxel = lo[tri] + torch.stack([local // (ext[:, 1] * ext[:, 2]), local // ext[:, 2] % ext[:, 1], local % ext[:, 2]], 1)\n        rel = tris[tri] - (voxel.float() + 0.5).unsqueeze(1)\n        voxel = voxel[_triangle_box_overlap(rel[:, 0], rel[:, 1], rel[:, 2])]\n        low, high = voxel // PATCH, (voxel + 1).clamp(max=resolution - 1) // PATCH\n        for x, y, z in itertools.product((low, high), repeat=3):\n            occupied[(x[:, 0] * grid + y[:, 1]) * grid + z[:, 2]] = True\n        start = stop\n    return occupied.view(grid, grid, grid).nonzero().int()",
      "outputs": []
    },
    {
      "id": "f7baf23d",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _mesh_patches(vertices, faces, resolution):\n    \"\"\"Patch coords of the mesh fitted into the grid, and the (center, scale) of the fit: a vertex v lands at the normalized\n    position u = (v - center) * scale / 2 in [-0.5, 0.5], which is sample (u + 0.5) * (resolution - 1) of the grid. Faces\n    with non-finite vertices are dropped; nothing left, or a single point, gives no patches.\"\"\"\n    faces = faces[vertices.isfinite().all(1)[faces].all(1)]\n    empty = torch.zeros((0, 3), dtype=torch.int32, device=vertices.device)\n    if faces.shape[0] == 0:\n        return empty, torch.zeros(3, device=vertices.device), 1.0\n    used = vertices[faces.unique()]\n    low, high = used.amin(0), used.amax(0)\n    # halved, the bbox math stays finite for coordinates near the float32 limit\n    center = low / 2 + high / 2\n    half_extent = float((high / 2 - low / 2).max())\n    if half_extent < torch.finfo(torch.float32).tiny:\n        return empty, center, 1.0\n    scale = 0.95 / half_extent\n    return _surface_patches((((vertices - center) * (scale / 2) + 0.5) * (resolution - 1))[faces], resolution), center, scale",
      "outputs": []
    },
    {
      "id": "4ac4e451",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _mesh_sdf(vertices, faces, coords, resolution):\n    \"\"\"The model's SDF of the mesh (vertices in sample units) at the samples of each patch, [N, 512]. The sign comes from\n    the angle-weighted pseudonormal of the closest feature, exact for closed meshes and local around holes.\"\"\"\n    device = vertices.device\n    vertices, inverse = vertices.unique(dim=0, return_inverse=True)  # welded, so edges and corners see all their faces\n    faces = inverse[faces]\n    tri = vertices[faces]\n    normal = F.normalize(torch.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], dim=1), dim=1)\n    angle = torch.acos((F.normalize(tri.roll(-1, 1) - tri, dim=2) * F.normalize(tri.roll(1, 1) - tri, dim=2)).sum(2).clamp(-1, 1))\n    vertex_normal = torch.zeros_like(vertices).index_add_(0, faces.flatten(), (angle.unsqueeze(2) * normal.unsqueeze(1)).flatten(0, 1))\n    edges = torch.stack([faces, faces.roll(-1, 1)], 2).sort(2).values  # edge k runs from corner k to k + 1\n    keys, edge_index = (edges[..., 0] * vertices.shape[0] + edges[..., 1]).unique(return_inverse=True)\n    edge_normal = torch.zeros(keys.shape[0], 3, device=device).index_add_(0, edge_index.flatten(), normal.repeat_interleave(3, 0))\n    bvh = _build_triangle_bvh(tri)\n    i = torch.arange(PATCH ** 3, device=device)\n    local = torch.stack([i // PATCH ** 2, i // PATCH % PATCH, i % PATCH], 1)\n    level = SURFACE_LEVEL.get(resolution, 0.0)\n    out = []\n    for patches in (coords.long() * PATCH).split(SDF_CHUNK // PATCH ** 3):\n        q = (patches.unsqueeze(1) + local).flatten(0, 1).float()\n        p, f = _closest_points_on_mesh_bvh(q, tri, bvh, return_face=True)\n        f = f.long()\n        bary = _barycentric(p, tri[f])\n        # a closest point on an edge or corner takes that feature's pseudonormal; the corner with the largest coordinate,\n        # or the edge opposite the smallest one\n        zero = bary < 1e-4\n        pseudo = torch.where((zero.sum(1) >= 2).unsqueeze(1), vertex_normal[faces[f, bary.argmax(1)]],\n                             torch.where(zero.any(1, keepdim=True), edge_normal[edge_index[f, (bary.argmin(1) + 1) % 3]], normal[f]))\n        d = q - p\n        sdf = torch.where((d * pseudo).sum(1) < 0, -d.norm(dim=1), d.norm(dim=1))\n        out.append((sdf / SDF_UNIT + level).clamp(-1, 1).view(-1, PATCH ** 3))\n    return torch.cat(out)",
      "outputs": []
    },
    {
      "id": "d32a0b19",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _view_weights(sdf, coords, resolution, directions):\n    \"\"\"How much each patch faces each view, given by its camera direction [V, 3]: the positive facing cosine to the\n    VIEW_SHARPNESS, [V, N]. The normal is the mean SDF gradient over the patch and its 26 neighbours, so patches without\n    surface take their neighbours' and the weights change smoothly between patches.\"\"\"\n    s = sdf.view(-1, PATCH, PATCH, PATCH)\n    gradient = []\n    for dim in (1, 2, 3):\n        a, b = s.narrow(dim, 0, PATCH - 1), s.narrow(dim, 1, PATCH - 1)\n        unclamped = (a.abs() < 1) & (b.abs() < 1)\n        gradient.append(((b - a) * unclamped).sum((1, 2, 3)) / unclamped.sum((1, 2, 3)).clamp(min=1))\n    grid = resolution // PATCH\n    dense = torch.zeros(3, grid, grid, grid, device=sdf.device)\n    index = tuple(coords.long().T)\n    dense[(slice(None),) + index] = torch.stack(gradient)\n    normal = F.normalize(F.avg_pool3d(dense[None], 3, stride=1, padding=1)[0][(slice(None),) + index], dim=0)\n    return (directions @ normal).clamp(min=0) ** VIEW_SHARPNESS",
      "outputs": []
    },
    {
      "id": "7f358bc1",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _sparse_surface_nets(sdf, coords, resolution):\n    \"\"\"Surface Nets over the cells whose 8 corner samples all exist: a vertex per surface cell at the mean of its edge\n    crossings, a quad per crossed edge. sdf [N, 512] holds each patch's samples, already offset by the surface level.\n    Returns vertices in sample units and faces.\"\"\"\n    device = sdf.device\n    r, grid = resolution, resolution // PATCH\n    sdf = sdf.reshape(-1)\n    patch_index = torch.full((grid,) * 3, -1, dtype=torch.int32, device=device)\n    patch_index[tuple(coords.long().T)] = torch.arange(coords.shape[0], dtype=torch.int32, device=device)\n\n    def sample(p):\n        \"\"\"Flat sample index of grid points p [..., 3], -1 where no patch holds them or they lie on the last plane.\"\"\"\n        q = torch.div(p, PATCH, rounding_mode=\"floor\").clamp_(max=grid - 1)\n        held = patch_index[q[..., 0], q[..., 1], q[..., 2]]\n        local = p - q * PATCH\n        index = held * PATCH ** 3 + (local[..., 0] * PATCH + local[..., 1]) * PATCH + local[..., 2]\n        return torch.where((held >= 0) & (p < r - 1).all(-1), index, -1)\n\n    i = torch.arange(PATCH ** 3, dtype=torch.int32, device=device)\n    local = torch.stack([i // PATCH ** 2, i // PATCH % PATCH, i % PATCH], 1)\n    corners = torch.tensor(CUBE_CORNERS, dtype=torch.int32, device=device)\n    edges = torch.tensor(CUBE_EDGES, device=device)\n    edge_start, edge_end = corners[edges[:, 0]].float(), corners[edges[:, 1]].float()\n    owned = torch.tensor(OWNED_EDGES, device=device)\n    cells, offsets, crossed, inside_first = [], [], [], []\n    for patches in (coords.int() * PATCH).split(CELL_CHUNK // PATCH ** 3):\n        points = (patches.unsqueeze(1) + local).reshape(-1, 1, 3)\n        index = sample(points + corners)\n        inside = sdf[index] < 0\n        surface = (index >= 0).all(1) & inside.any(1) & ~inside.all(1)\n        s, inside = sdf[index[surface]], inside[surface]\n        cut = inside[:, edges[:, 0]] != inside[:, edges[:, 1]]\n        t = torch.where(cut, s[:, edges[:, 0]] / (s[:, edges[:, 0]] - s[:, edges[:, 1]]), 0.0).unsqueeze(-1)\n        crossings = (edge_start + (edge_end - edge_start) * t) * cut.unsqueeze(-1)\n        cells.append(points[surface, 0])\n        offsets.append(crossings.sum(1) / cut.sum(1, keepdim=True))\n        crossed.append(inside[:, owned] != inside[:, 6:7])\n        inside_first.append(inside[:, owned])\n    cells, offsets, crossed, inside_first = torch.cat(cells), torch.cat(offsets), torch.cat(crossed), torch.cat(inside_first)\n    # the quads face -axis, so those whose edge leaves the inside towards +axis are flipped\n    faces = []\n    for flip in (True, False):\n        vertices, f = flexible_dual_grid_to_mesh(cells, offsets, crossed & (inside_first == flip), None, [[0, 0, 0], [r, r, r]], grid_size=r)\n        faces.append(f.flip(1) if flip else f)\n    return vertices, torch.cat(faces)",
      "outputs": []
    },
    {
      "id": "32421fda",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _encode_views(clip_vision, views, resolutions):\n    \"\"\"DINOv3 features of each view [(image, mask)] at each stage resolution: {resolution: [B, views, tokens, channels]}.\"\"\"\n    encode_device = clip_vision.load_device\n    batch = views[0][0].shape[0]\n    pixels = torch.cat([torch.stack([_prepare_image(image[i % image.shape[0]].to(encode_device), mask[i % mask.shape[0]].to(encode_device))\n                                     for i in range(batch)]) for image, mask in views])\n    mean = torch.tensor(clip_vision.image_mean, device=encode_device).view(1, 3, 1, 1)\n    std = torch.tensor(clip_vision.image_std, device=encode_device).view(1, 3, 1, 1)\n    comfy.model_management.load_model_gpu(clip_vision.patcher)\n    contexts = {}\n    for resolution in resolutions:\n        stage_pixels = pixels if resolution == IMAGE_SIZE else F.interpolate(pixels, size=(resolution, resolution), mode=\"bicubic\", antialias=True)\n        cond = torch.cat(clip_vision.model.get_intermediate_sequences((stage_pixels - mean) / std, DINO_LAYERS), dim=-1)\n        contexts[resolution] = cond.to(comfy.model_management.intermediate_device()).unflatten(0, (len(views), batch)).transpose(0, 1).contiguous()\n    return contexts",
      "outputs": []
    },
    {
      "id": "4ad4328b",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _stage(images, meshes, resolution):\n    \"\"\"positive, negative and latent of one stage: the meshes [(vertices, faces)] voxelized at `resolution`, with that\n    resolution's features of the views in `images`.\"\"\"\n    if resolution not in images[\"contexts\"]:\n        raise ValueError(f\"Direct3D-V3: the conditioning holds no image features for a {resolution} stage, as its first stage ran at a higher resolution.\")\n    device = comfy.model_management.get_torch_device()\n    contexts = images[\"contexts\"][resolution]\n    directions = torch.tensor([(0.0, 0.0, 1.0)] + [VIEWS[side][1] for side in images[\"views\"]], device=device)\n    coords, frames, sdfs, view_weights = [], [], [], []\n    for vertices, faces in meshes:\n        c, center, scale = _mesh_patches(vertices, faces, resolution)\n        faces = faces[vertices.isfinite().all(1)[faces].all(1)]\n        vertices = ((vertices - center) * (scale / 2) + 0.5) * (resolution - 1)\n        sdf = _mesh_sdf(vertices, faces, c, resolution) if c.shape[0] else torch.zeros(0, PATCH ** 3, device=device)\n        if images[\"views\"]:\n            weights = _view_weights(sdf, c, resolution, directions)\n            weights[0] += FRONT_FLOOR\n            view_weights.append((weights[1:] / weights.sum(0)).cpu())\n        coords.append(c.cpu())\n        sdfs.append(sdf.cpu())\n        frames.append({\"center\": center.cpu(), \"scale\": scale})\n    counts = [c.shape[0] for c in coords]\n    extras = {\"direct3d_coords\": torch.cat(coords), \"direct3d_coord_counts\": counts, \"direct3d_resolution\": resolution}\n    if images[\"views\"]:\n        extras.update({\"direct3d_view_weights\": torch.cat(view_weights, 1), \"direct3d_view_turns\": [VIEWS[side][0] for side in images[\"views\"]]})\n    # the latent starts as the mesh's own SDF, so denoise below 1 refines the mesh instead of regenerating it\n    samples = torch.zeros(len(counts), PATCH ** 3, max(counts), 1)\n    for i, sdf in enumerate(sdfs):\n        samples[i, :, :counts[i], 0] = sdf.T\n    latent = {\"samples\": samples, \"direct3d_frames\": frames, **extras}\n    positive = node_helpers.conditioning_set_values([[contexts[:, 0], {}]], {**extras, \"direct3d_images\": images})\n    if images[\"views\"]:\n        positive = node_helpers.conditioning_set_values(positive, {\"direct3d_view_context\": contexts[:, 1:]})\n    # The reference's negative is zeros_like(cond); the model skips the cross-attention of an all-zero context, so a single\n    # zero token is the same negative without the memory.\n    negative = node_helpers.conditioning_set_values([[contexts.new_zeros(contexts.shape[0], 1, contexts.shape[-1]), {}]], extras)\n    return IO.NodeOutput(positive, negative, latent)",
      "outputs": []
    },
    {
      "id": "2b414eeb",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "def _decode(samples):\n    \"\"\"Surface Nets of every latent row in the frame of the mesh it came from: [(vertices, faces)] on the torch device.\"\"\"\n    resolution = samples[\"direct3d_resolution\"]\n    counts = samples[\"direct3d_coord_counts\"]\n    items = samples[\"direct3d_coords\"].split(counts)\n    device = comfy.model_management.get_torch_device()\n    meshes = []\n    for row in range(samples[\"samples\"].shape[0]):\n        i = row % len(counts)  # latent rows cycle through the meshes, as in sampling\n        frame = samples[\"direct3d_frames\"][i]\n        sdf = samples[\"samples\"][row, :, :counts[i], 0].transpose(0, 1).to(device, torch.float32) - SURFACE_LEVEL.get(resolution, 0.0)\n        v, f = _sparse_surface_nets(sdf, items[i].to(device), resolution)\n        # a fit to coordinates near the float32 limit could overflow on the way back\n        v = ((v / (resolution - 1) - 0.5) * min(2 / frame[\"scale\"], FLOAT_MAX) + frame[\"center\"].to(device)).clamp(-FLOAT_MAX, FLOAT_MAX)\n        meshes.append((v, f))\n    return meshes",
      "outputs": []
    },
    {
      "id": "bd162888",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Direct3DV3Conditioning(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        return IO.Schema(\n            node_id=\"Direct3DV3Conditioning\",\n            display_name=\"Direct3D-V3 Conditioning\",\n            category=\"model/conditioning/direct3d_v3\",\n            description=\"Encodes the images and voxelizes the mesh into the sparse structure of the first Direct3D-V3 stage. The stages are \"\n                        \"512, 1024 and 1536, each with its own model; the cascade can start at any of them, and Direct3D-V3 Upsample Stage \"\n                        \"sets up the later ones.\",\n            inputs=[\n                IO.ClipVision.Input(\"clip_vision\", tooltip=\"DINOv3 ViT-H/16+.\"),\n                IO.Combo.Input(\"resolution\", options=[str(r) for r in STAGES], default=\"512\",\n                               tooltip=\"SDF grid of this stage; use the model of the same resolution. The images are also encoded for the later stages.\"),\n                IO.Mesh.Input(\"mesh\", tooltip=\"The coarse mesh in the orientation of the front image.\"),\n                IO.Image.Input(\"front_image\", tooltip=\"The front image, aligned with the mesh. Clay renders or normal-map images give the most surface detail; detail \"\n                                                    \"that is only painted in a colour photo is mostly lost.\"),\n                IO.Mask.Input(\"front_mask\", optional=True, tooltip=\"Foreground mask, e.g. from Remove Background. Without one the whole image is the subject.\"),\n            ] + [input for side in VIEWS for input in (\n                IO.Image.Input(f\"{side}_image\", optional=True, advanced=True,\n                               tooltip=f\"The character's {side} side, seen square on, framed (same scale and height) and lit like the front image. Every \"\n                                       \"step also predicts the mesh from each extra view, blended in where the surface faces that view.\"),\n                IO.Mask.Input(f\"{side}_mask\", optional=True, advanced=True, tooltip=f\"Foreground mask of the {side} image.\"))],\n            outputs=[\n                IO.Conditioning.Output(display_name=\"positive\"),\n                IO.Conditioning.Output(display_name=\"negative\"),\n                IO.Latent.Output(),\n            ],\n        )\n\n    @classmethod\n    def execute(cls, clip_vision, resolution, mesh, front_image, front_mask=None, **extra_views) -> IO.NodeOutput:\n        resolution = int(resolution)\n\n        def fit_mask(m, images):\n            if m is None:\n                return torch.ones(images.shape[:3])\n            return F.interpolate(m.unsqueeze(1), size=images.shape[1:3], mode=\"bilinear\").squeeze(1) if m.shape[1:] != images.shape[1:3] else m\n\n        views = [side for side in VIEWS if extra_views.get(f\"{side}_image\") is not None]\n        contexts = _encode_views(clip_vision, [(front_image, fit_mask(front_mask, front_image))] + [(extra_views[f\"{side}_image\"], fit_mask(extra_views.get(f\"{side}_mask\"), extra_views[f\"{side}_image\"]))\n                                                                                                    for side in views],\n                                 [r for r in STAGES if r >= resolution])\n        device = comfy.model_management.get_torch_device()\n        meshes = []\n        for i in range(mesh.vertices.shape[0]):\n            vertices, faces = get_mesh_batch_item(mesh, i)[:2]\n            meshes.append((vertices.to(device, torch.float32), faces.to(device).long()))\n        return _stage({\"contexts\": contexts, \"views\": views}, meshes, resolution)",
      "outputs": []
    },
    {
      "id": "f5fd88e3",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Direct3DV3UpsampleStage(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        return IO.Schema(\n            node_id=\"Direct3DV3UpsampleStage\",\n            display_name=\"Direct3D-V3 Upsample Stage\",\n            category=\"model/conditioning/direct3d_v3\",\n            description=\"Sets up the next stage of the cascade from the previous stage's sampled latent: decodes it and voxelizes it at the \"\n                        \"higher resolution, with the image features of the first stage.\",\n            inputs=[\n                IO.Conditioning.Input(\"positive\", tooltip=\"The positive of the previous stage.\"),\n                IO.Latent.Input(\"samples\", tooltip=\"The previous stage's sampled latent.\"),\n                IO.Combo.Input(\"resolution\", options=[str(r) for r in STAGES[1:]], default=\"1024\", tooltip=\"SDF grid of this stage; use the model of the same resolution.\"),\n            ],\n            outputs=[\n                IO.Conditioning.Output(display_name=\"positive\"),\n                IO.Conditioning.Output(display_name=\"negative\"),\n                IO.Latent.Output(),\n            ],\n        )\n\n    @classmethod\n    def execute(cls, positive, samples, resolution) -> IO.NodeOutput:\n        images = positive[0][1].get(\"direct3d_images\")\n        if images is None:\n            raise ValueError(\"Direct3D-V3: the positive comes from no Direct3D-V3 Conditioning.\")\n        meshes = [(v, f.long()) for v, f in _decode(samples)]\n        return _stage(images, meshes, int(resolution))",
      "outputs": []
    },
    {
      "id": "7ccc5278",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Direct3DV3Decode(IO.ComfyNode):\n    @classmethod\n    def define_schema(cls):\n        return IO.Schema(\n            node_id=\"Direct3DV3Decode\",\n            display_name=\"Direct3D-V3 Decode\",\n            category=\"model/latent/direct3d_v3\",\n            description=\"Extracts the surface of the sampled SDF (Surface Nets) in the frame of the input mesh.\",\n            inputs=[IO.Latent.Input(\"samples\")],\n            outputs=[IO.Mesh.Output(\"mesh\")],\n        )\n\n    @classmethod\n    def execute(cls, samples) -> IO.NodeOutput:\n        meshes = _decode(samples)\n        vertices, faces = [v.cpu() for v, _ in meshes], [f.int().cpu() for _, f in meshes]\n        if len(vertices) == 1:\n            return IO.NodeOutput(Types.MESH(vertices=vertices[0].unsqueeze(0), faces=faces[0].unsqueeze(0)))\n        return IO.NodeOutput(pack_variable_mesh_batch(vertices, faces))",
      "outputs": []
    },
    {
      "id": "208c8e30",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "class Direct3DV3Extension(ComfyExtension):\n    @override\n    async def get_node_list(self) -> list[type[IO.ComfyNode]]:\n        return [\n            Direct3DV3Conditioning,\n            Direct3DV3UpsampleStage,\n            Direct3DV3Decode,\n        ]",
      "outputs": []
    },
    {
      "id": "e814f21a",
      "cell_type": "code",
      "metadata": {},
      "execution_count": null,
      "source": "async def comfy_entrypoint() -> Direct3DV3Extension:\n    return Direct3DV3Extension()",
      "outputs": []
    }
  ]
}