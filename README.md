# AI Animation 3D Models — Image-to-3D Character Benchmark

Benchmark of open image-to-3D models for generating textured 3D characters from a single
front-facing reference image, run on **free tiers only** (Google Colab T4 16GB and
Hugging Face ZeroGPU Spaces). Four AI-generated character references were used
(756×1344, full-body, neutral pose, plain background — see `character/`).

> Full raw numbers: [`outputs/BENCHMARK.md`](outputs/BENCHMARK.md) ·
> Model shortlist that motivated this: [`INSTRUCTION.md`](INSTRUCTION.md)

## TL;DR findings

1. **TRELLIS.2 makes the best characters — especially faces.** At 1024 cascade its glasses,
   pupils, brows, nose and mouth are coherent and symmetrical, where the smaller models
   produce spiral decals (SF3D) or ghosted smears (InstantMesh). Cost: a dense
   ~143k-face mesh that still needs decimation/retopology + rigging, and free-tier access
   is the bottleneck (see below).
2. **Stable Fast 3D is the most reliable free/local option.** ~57–76s per character on a
   Colab T4, 10.5GB peak VRAM, crisp 1024² PBR texture, clean 30k-remeshed GLB. Weaknesses:
   flat/slab side profile, claw-like hands, and faces fail close-up (glasses become spirals).
3. **InstantMesh-large does not fit a 16GB T4** — its flexicubes extraction tries a single
   15.0GiB allocation and OOMs. The smaller `base` config works (135s) with better body
   depth than SF3D, but the muddiest texture and worst face of the three.
4. **No model produces a usable close-up face from a single front view.** Features are
   texture-painted onto a flat face (1024² atlas ⇒ ~150px for the whole face), and thin
   structures like glasses are the first thing destroyed. Faces are acceptable at
   full-body distance on TRELLIS.2 only.
5. **No output is watertight or rigged.** Every mesh needs retopology + auto-rigging
   (Blender/Mixamo) before animation, regardless of model.
6. **Environment friction dominates real-world cost.** Colab now ships Python 3.13 /
   torch 2.14 / CUDA 13 / gcc 13; these 2024–25 repos need Python 3.10 / CUDA 12.1 /
   gcc ≤12. Isolated venvs + a side-installed CUDA 12.1 toolkit + gcc-12 were required.
   SF3D weights are HF-gated (used an ungated mirror); TRELLIS.2's official Space needs a
   ZeroGPU duration above the free cap (used a community mirror instead).

## Visual results

**Interactive 3D viewer:** https://annasblackhat.github.io/ai-animation-3d-model/ —
drag to rotate the actual GLB meshes (Maya ×3 models + Troy/Einstein/Specialist), with the
original reference beside each model.

Same Maya input through three models (front view). Note the glasses: spiral decal (SF3D),
ghosted double-image (InstantMesh), coherent rings with pupils (TRELLIS.2):

![Maya: original vs SF3D vs InstantMesh vs TRELLIS.2](outputs/comparisons/Maya_models_faceoff.png)

Turntables (rendered from the GLBs, 12 azimuths):

![Maya TRELLIS.2 turntable](outputs/comparisons/Maya_trellis2_turntable.gif)
![Maya Stable Fast 3D turntable](outputs/comparisons/Maya_sf3d_turntable.gif)

<details>
<summary>Per-character: original vs Stable Fast 3D (front + back)</summary>

![Maya original vs SF3D](outputs/comparisons/Maya_original_vs_sf3d.png)
![Troy original vs SF3D](outputs/comparisons/Troy_original_vs_sf3d.png)
![Albert-Einstein original vs SF3D](outputs/comparisons/Albert-Einstein_original_vs_sf3d.png)
![Specialist original vs SF3D](outputs/comparisons/Specialist_original_vs_sf3d.png)
![Maya original vs TRELLIS.2](outputs/comparisons/Maya_original_vs_trellis2.png)

</details>

## Direct3D-V3 refinement on free Colab (TRELLIS.2 → Direct3D-V3)

Following the agent brief in `~/Downloads/Direct3D-V3 on free Colab agent brief.md`
(ComfyUI headless via API, INT8 weights, geometry-only coarse + refinement):

![Maya coarse vs Direct3D refined](outputs/comparisons/Maya_direct3d_coarse_vs_refined.png)

| Stage | Wall | Peak VRAM | Output |
|---|---|---|---|
| TRELLIS.2 coarse (grid 32, no texture) | 90s | 6,087MB | `Maya_trellis2_coarse_geometry.glb` (25MB, 1.49M faces) |
| Direct3D-V3 refine 512→1024 (15 steps, CFG 4) | 225s | 7,879MB | refined512 (25MB) + refined1024 (116MB*) |
| Direct3D-V3 1536 (fresh session) | 717s | 10,607MB | refined1536 (208MB*) |

\*Full-res 1024/1536 GLBs exceed GitHub's 100MB file limit — repo carries 250k-face previews
(`*_preview250k.glb`); full meshes are reproducible from the notebook.
Refinement removes the coarse mesh's contour ripples and yields smooth, detailed *untextured*
geometry (crisp glasses/pupils/lips/hair grooves) — best face geometry of all models tested,
but still needs texture + retopo + rigging for production.
Full metrics, failures, and versions: [`outputs/DIRECT3D_V3_REPORT.md`](outputs/DIRECT3D_V3_REPORT.md) ·
Repro notebook: [`notebooks/Direct3D-V3_free_Colab.ipynb`](notebooks/Direct3D-V3_free_Colab.ipynb)

**Decimation + texturing test (follow-up):** the refined-1024 mesh decimated to
**100k faces** (1.9MB; original kept). TRELLIS.2's own voxel-colour transfer
(PaintMesh/BakeTexture) does *not* cleanly fit the refined mesh (mostly-unpainted vertices,
darkened colours, skin bleeding through sleeves). **UltraTex** (FLUX.2-klein multiview
painting, Linux-untested upstream) ran on the T4 after three documented patches
(xatlas install, Xvfb display, dense-debug backend) and produced the best complete local
character: correct colours front and back, no back-hair slit. Head-to-head vs the
TRELLIS.2 Space GLB — Space wins front texture fidelity, UltraTex wins back coherence and
geometry smoothness:

![Maya: TRELLIS.2 Space GLB vs Direct3D 100k + UltraTex](outputs/comparisons/Maya_space_vs_direct3d_ultratex.png)

**Rigging experiment (Maya):** UniRig skeleton prediction works on a T4 (52 bones in 72s,
after disabling FlashAttention paths), but its skinning checkpoint needs FlashAttention-class
hardware (T4/SM75 has no kernels; SDPA substitution breaks checkpoint weights).
Fallback scripted Blender rig delivered (`Maya_blender_rigged_v2.glb`, 21 joints):
arm-raise/head-turn pose tests pass; leg chain still needs axis/weight fixes.
Details: [`outputs/RIGGING_REPORT.md`](outputs/RIGGING_REPORT.md), pose renders in `outputs/posetests_v2/`.

## Apple FLiTo (`ml-flito`) on free Colab T4 (`farmer.png` + `Maya.png`)

Evaluated [`apple-aiml-research/ml-flito`](https://github.com/apple-aiml-research/ml-flito)
(1-step, 4-step DMD-init, and 25-step flow-matching teacher) on a free Colab T4 (15 GB VRAM,
12 GB system RAM) using its **SDF mesh** decoder (`.glb` with per-vertex colours):

![Farmer: original vs FLiTo 1-step vs 4-step vs 25-step teacher](outputs/comparisons/farmer_flito_comparison.png)

| Model | Character | Gen (VRAM) | SDF Mesh (VRAM) | Output | Mesh |
|---|---|---|---|---|---|
| `flito_1step` (1 step, meanflow) | `farmer` | 4.66s (8,951MB) | 7.37s (10,450MB) | `outputs/flito/farmer_flito_1step_sdf.glb` (9.10MB) | 149k v / 298k f |
| `flito_4step_dmdinit` (4 steps, euler) | `farmer` | 10.98s (8,175MB) | 8.43s (9,652MB) | `outputs/flito/farmer_flito_4step_dmdinit_sdf.glb` (10.09MB) | 165k v / 330k f |
| `flito_teacher_fm` (25 Heun steps, CFG 3) | `farmer` | 212.30s (8,321MB) | 13.10s (9,643MB) | `outputs/flito/farmer_flito_teacher_fm_sdf.glb` (10.95MB) | 179k v / 359k f |
| `flito_1step` (1 step, meanflow) | `Maya` | 3.05s (9,165MB) | 1.43s (9,661MB) | `outputs/flito/Maya_flito_1step_sdf.glb` (7.46MB) | 122k v / 244k f |
| `flito_4step_dmdinit` (4 steps, euler) | `Maya` | 9.23s (8,404MB) | 1.87s (8,885MB) | `outputs/flito/Maya_flito_4step_dmdinit_sdf.glb` (7.69MB) | 126k v / 252k f |
| `flito_teacher_fm` (25 Heun steps, CFG 3) | `Maya` | 211.01s (8,548MB) | 1.49s (8,881MB) | `outputs/flito/Maya_flito_teacher_fm_sdf.glb` (7.77MB) | 127k v / 255k f |

**T4 / 12 GB RAM adaptation notes:**
- `ml-flito` targets Ampere+ (`8.0;9.0;10.0`) with `flash-attn` and `bfloat16`. On T4 (SM 7.5):
  installed `torch 2.9.1+cu128`, `xformers 0.0.33.post2`, `spconv-cu126`, minimal `cuda-nvcc-12-8`
  to build `pytorch3d 0.7.9` (`TORCH_CUDA_ARCH_LIST=7.5`), stubbed `kaolin.utils.testing.check_tensor`
  and `spz`, set `ATTN_BACKEND=xformers` + `TORCH_COMPILE_DISABLE=1`, and mapped `bfloat16` autocast
  to `float16`.
- `LiToDiTTrainer` init spikes >12 GB CPU RAM on Colab; resolved by setting `skip_fd_losses=True`,
  `torch.load(..., mmap=True)`, and instantiating under `with torch.device("cuda"):` (~6.8 GB RAM,
  ~8.1 GB VRAM).
- **Quality takeaway:** Surprisingly strong on stylized characters despite Objaverse training —
  `Maya` gets coherent glasses and pupils (comparable to TRELLIS.2), and `farmer` (T-pose) gets
  clean front/back geometry, fingers, and apron details even at 1 step (~4.7s), with `teacher_fm`
  giving the sharpest surface and boot/apron detail. Outputs are non-watertight vertex-colored meshes
  (AMLR non-commercial research license).

**Rigging & skinning (`farmer_flito_rigged.glb`):**
`farmer_flito_teacher_fm_sdf.glb` (179k verts, 359k faces) was canonicalized to upright Z-up
(`export_yup=True` in GLB) and rigged/skinned in headless Blender 4.2 (`bpy`) with a 21-bone
T-pose armature, aligned bone rolls `(0, -1, 0)` for sagittal knee/spine bending, strict arm-zone
isolation, and smooth head/neck blending → [`outputs/farmer_flito_rigged.glb`](outputs/farmer_flito_rigged.glb)
(13.7 MB). Arm raise, head turn, leg lift, and crouch pose tests all pass cleanly (minor apron-skirt
stretch during deep crouch since the apron is part of the single unsegmented SDF mesh):

![Farmer rig pose tests](outputs/comparisons/farmer_rig_posetests.png)

## Results

### Maya (all models compared)

| | Stable Fast 3D | InstantMesh-base | InstantMesh-large | TRELLIS.2 512 | TRELLIS.2 1024 |
|---|---|---|---|---|---|
| Where | Colab T4 | Colab T4 | Colab T4 | HF Space (mirror) | HF Space (mirror) |
| Wall time | 116s¹ | 135s¹ | 219s → OOM | 56s | 54s |
| Peak VRAM | 10,461MB | fits | 15.0GiB single alloc → OOM | A10G (Space) | A10G (Space) |
| Output | `Maya_sf3d_30k.glb` 1.9MB | `Maya_im_base.glb` 1.5MB | — | `Maya_trellis2_mirror512.glb` 12MB | `Maya_trellis2_mirror1024.glb` 12MB |
| Mesh | 35k v / 55.9k f | 20.9k v / 33.9k f | — | 107k v / 146k f | 107k v / 143k f |
| Face | Glasses = spiral decals, no nose/mouth | Glasses ghosted/double-image | — | Coherent glasses, blank-disc eyes | Pupils+brows+nose+lips present; best of test |
| Body | Crisp texture, flat side profile | Natural depth, muddy texture | — | Solid; hair near-black, back-of-hair slit | Same as 512, sharper |

¹ First run including model downloads. Warm SF3D runs: 57–76s.

### Remaining characters (SF3D on Colab T4)

TRELLIS.2 generation for these was blocked by free ZeroGPU quota exhaustion
(240s charged per job vs ~80s left; inputs already preprocessed for a later retry).

| Character | Wall | Output | Notes |
|---|---|---|---|
| Troy | 76s | `outputs/Troy_sf3d_30k.glb` | Orange sweater/jeans/socks; face cleaner than Maya's (no glasses) |
| Albert-Einstein | 59s | `outputs/Albert-Einstein_sf3d_30k.glb` | Best SF3D face — wild hair, mustache, big nose all read |
| Specialist | 57s | `outputs/Specialist_sf3d_30k.glb` | Lab coat/red shoes good; glasses faint, chest pens are smudges |

Visual proof (front/side/back textured renders): `outputs/renders/*_front_side_back.png`,
face crops in `outputs/renders/crops/`.

## Recommendation

- **Hero characters / faces matter:** TRELLIS.2 at 1024 (official Space with a PRO
  account, or a local 24GB+ GPU), then simplify → retopologize → rig.
- **Fast iteration / blockout on free hardware:** SF3D on Colab T4 — set up once
  (~10 min), then ~1 min per character.
- **Skip on 16GB:** InstantMesh-large (flexicubes OOM) and Hunyuan3D-2.1 full pipeline
  (shape+texture stages exceed a single T4; see `INSTRUCTION.md` for the Kaggle 2×T4 split).

## Reproduce

### SF3D on Colab (proven path)

```bash
colab new -s bench3d --gpu T4          # or any T4 session
# upload work/install_sf3d_final.sh + square-padded inputs, launch detached:
bash install_sf3d_final.sh             # py3.10 venv, torch2.4+cu121, CUDA12.1 toolkit,
                                       # gcc-12, mirror weights, compiled extensions
bash run_sf3d_all.sh                   # per character: 1024 tex, triangle remesh → 30k
```

Key pins/fixes (all in `work/install_sf3d_final.sh`): `TORCH_CUDA_ARCH_LIST=7.5`,
`CPPFLAGS="-include utility"`, `CC/CXX/CUDAHOSTCXX=gcc-12`, `CUDA_HOME=/usr/local/cuda-12.1`,
weights from ungated mirror `patrickbdevaney/stable-fast-3d` (official
`stabilityai/stable-fast-3d` is gated), `--no-build-isolation` for the two C++/CUDA extensions.

### TRELLIS.2 via HF Space

`work/run_trellis2_mirror1024.py` (gradio_client, seed 42, 1024 cascade, texture 2048,
decimation 150k, ~55s). Read `~/.zshrc` for the HF token without printing it.
The official `microsoft/TRELLIS.2` Space rejects free accounts
(`requested GPU duration 360s larger than maximum allowed`); the mirror used here is
`prithivMLmods/TRELLIS.2-Text-to-3D` (`@spaces.GPU(duration=120)`). Free ZeroGPU quota
observed: ~240s charged per job, ~800s/day, resetting daily.

### InstantMesh (base only, on 16GB)

`work/run_im_base.sh` — era pins required (torch 2.1.0+cu121, xformers 0.0.22,
diffusers 0.20.2, hub 0.17.3, accelerate 0.21.0, numpy 1.26.4); the stock
`requirements.txt` pulls latest torch/hub and breaks. Use `configs/instant-mesh-base.yaml`,
not `-large`.

### Local inspection

```bash
uv run --with trimesh --with matplotlib python work/inspect_models.py
# stats (verts/faces/extents/watertight) + textured front/side/back renders
```

## Repository layout

```
character/            input reference images (Maya, Troy, Albert-Einstein, Specialist)
outputs/              GLB/OBJ meshes, BENCHMARK.md (raw tables), renders/
work/                 repro scripts (install/run/inspect), preprocessed inputs, logs
INSTRUCTION.md        original model shortlist + Colab suitability notes
```

## Limitations & next steps

- Single front view only — back of head/body is hallucinated (TRELLIS.2 even leaves a
  skin slit at the back of Maya's hair). Multi-view input would help faces/backs.
- Faces still need dedicated work for animation close-ups (head rebuild or texture repaint).
- Not yet tried: CharacterGen (canonical A-pose/rigging), Hunyuan3D-2.1 shape-only on T4,
  TRELLIS.2 for Troy/Einstein/Specialist (quota-blocked, inputs ready).

## Licenses

Model weights/code keep their upstream licenses (TRELLIS.2 / TripoSR-lineage MIT where
applicable; SF3D under Stability AI Community License; InstantMesh Apache-2.0).
Character reference images and generated meshes in this repo are the author's own outputs.
