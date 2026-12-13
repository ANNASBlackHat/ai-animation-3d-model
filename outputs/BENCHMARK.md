# Image-to-3D Benchmark — Maya (Colab T4, 15.36 GiB)

Date: 2026-12-13 · Session: `bench3d` (Tesla T4, stopped after run)
Input: `character/Maya.jpeg` padded to square 1344×1344 (`work/prepped/Maya_square.png`); each pipeline ran its own rembg.

## Results

| | Stable Fast 3D | InstantMesh-base | InstantMesh-large |
|---|---|---|---|
| Weights | `patrickbdevaney/stable-fast-3d` mirror (official repo is HF-gated; no token available) | `TencentARC/InstantMesh` + `sudo-ai/zero123plus-v1.2` | same |
| Env (isolated py3.10 venv) | torch 2.4.0+cu121 | torch 2.1.0+cu121, xformers 0.0.22, diffusers 0.20.2 | same |
| Wall time (incl. first-run downloads) | 116 s | 135 s | 219 s → **OOM, no output** |
| Inference itself | ~30 s (1 iter) + rembg | 75-step diffusion ~40 s + reconstruction | died at flexicubes extraction |
| Peak VRAM | 10,461 MB (self-reported) | n/a (fits; process ~4 GB at failure point of large) | single 15.0 GiB alloc → OOM on 14.56 GiB |
| Output | `Maya_sf3d_30k.glb` 1.9 MB, PBR texture 1024² | `Maya_im_base.glb` 1.5 MB (converted from OBJ+PNG+MTL), texture 1024² | — |
| Mesh | 35,038 verts (UV seams; 27,951 pre-split) / 55,898 faces, remeshed `triangle`→30k target, not watertight | 20,865 verts / 33,900 faces, not watertight | — |
| Extents (h=1) | 0.55w × 1.0h × 0.21d — **very flat side profile** | 0.27w × 1.0h × 0.56d (Z-up OBJ) — natural depth | — |

## Visual verdict (see `renders/*_front_side_back.png`, textured)

- **SF3D**: crispest texture; glasses/eyes readable from front, clean teal hoodie/dark pants/white shoes, clean back (no face hallucination). Weaknesses: face slightly warped, fingers claw-like/merged, side profile slab-flat and legs merge side-on.
- **InstantMesh-base**: better proportions and depth, better separated fingers/shoes, plausible back. Weaknesses: texture darker/muddier, glasses fainter, face less sharp than SF3D.
- Neither is rigged or watertight — both need retopology + auto-rig (Blender/Mixamo) before animation, per `INSTRUCTION.md`.

## Environment gotchas hit (all fixed on-VM)

1. Colab ships Python 3.13 / torch 2.14 / nvcc 13.0 / gcc 13 — both repos need py3.10 + CUDA ≤12.1 + gcc ≤12. Fixed with uv-provided CPython 3.10, isolated venvs, official CUDA 12.1 toolkit runfile, `apt install gcc-12 g++-12`.
2. SF3D `texture_baker`/`uv_unwrapper` are compiled extensions: need `CPPFLAGS="-include utility"`, `TORCH_CUDA_ARCH_LIST=7.5`, `--no-build-isolation`.
3. InstantMesh `requirements.txt` is unpinned where it hurts: pytorch-lightning pulls latest torch, hub/accelerate latest break diffusers 0.20.2. Restored era pins: hub 0.17.3, accelerate 0.21.0, numpy 1.26.4, bitsandbytes 0.41.1, torchmetrics 1.1.0, setuptools 69.5.1, onnxruntime-gpu 1.17.1.
4. `MPLBACKEND` leaked from the Colab kernel env breaks matplotlib imports — force `Agg` in subprocess scripts.

## Repro

Scripts in `work/` (`install_sf3d.sh`→`repair2.sh`, `run_sf3d.sh`, `run_im_base.sh`, `inspect_models.py`).
Next candidates: CharacterGen (riggable A-pose), TRELLIS 2 via HF Space, or SF3D/IM on Troy/Einstein/Specialist (Einstein hair + Specialist lab coat/glasses are good stress tests).

## Addendum — TRELLIS.2 face test (same Maya input, seed 42)

Official Space `microsoft/TRELLIS.2` rejected the job: ZeroGPU requested duration 360s exceeds the free-tier cap for the account in `~/.zshrc` `HF_TOKEN` (token used, never printed). All other TRELLIS.2 mirrors checked were PAUSED/ERROR except `prithivMLmods/TRELLIS.2-Text-to-3D` (unofficial mirror, same pipeline code, `@spaces.GPU(duration=120)`), which worked:

| TRELLIS.2 (mirror Space) | 512 cascade | 1024 cascade |
|---|---|---|
| Wall time | 56 s | 54 s |
| Output | `Maya_trellis2_mirror512.glb` 12 MB | `Maya_trellis2_mirror1024.glb` 12 MB |
| Mesh | 107,323 verts / 145,714 faces | 107,091 verts / 143,375 faces (decimation target was 150k — very dense, will need decimation+retopo for rigging) |
| Texture | PBR, 2048² requested | PBR, 2048² |
| Face (crops in `renders/crops/trellis2*_face_crop.png`) | Glasses are coherent thick rings, nose+lips present, but eyes are blank white discs | **Best face of the three models**: dark oval pupils inside round glasses, brows, nose bulge, smile all present and symmetrical. Still stylized — eyes have no iris/sclera detail, glasses rings are thick, skin/hoodie texture is speckled, hair renders near-black, and the back of the hair has a skin-colored slit artifact. Usable at normal viewing distance; not close-up quality. |

Verdict: TRELLIS.2 > SF3D > InstantMesh-base on faces and overall coherence, at the cost of a 143k-face mesh and dependence on a third-party Space mirror (official Space needs a PRO-duration account). Input to the Space was SF3D's rembg output (`outputs/Maya_sf3d_input.png`) via its `/preprocess_image` endpoint. Scripts: `work/run_trellis2_space.py` (official, fails on duration), `work/run_trellis2_mirror.py` / `run_trellis2_mirror1024.py`.

## Addendum 2 — SF3D set for remaining characters (Colab T4)

TRELLIS.2 for Troy/Einstein/Specialist was blocked by free ZeroGPU quota exhaustion (240s requested/job vs 80s left, reset ~23h; preprocess outputs already saved in `work/prepped/*_trellis_input.png` for instant regeneration later). Fallback chosen: SF3D on Colab (env rebuilt via `work/install_sf3d_final.sh`, runs via `work/run_sf3d_all.sh`), same settings as Maya (1024 tex, triangle remesh→30k):

| Character | Wall | Peak VRAM (self-reported) | Output | Mesh (post-split verts/faces) |
|---|---|---|---|---|
| Troy | 76 s | 10,461 MB | `outputs/Troy_sf3d_30k.glb` 2.0 MB | 37,647 / 55,714 |
| Albert-Einstein | 59 s | 10,461 MB | `outputs/Albert-Einstein_sf3d_30k.glb` 2.1 MB | 38,009 / 56,312 |
| Specialist | 57 s | 10,461 MB | `outputs/Specialist_sf3d_30k.glb` 2.0 MB | 36,420 / 56,204 |

Visuals (`renders/*_sf3d_front_side_back.png`): orange sweater/jeans/socks (Troy), wild white hair + mustache + big nose (Einstein — best SF3D face, features are large/high-contrast), white lab coat + red shoes + chest pens as tiny smudges (Specialist). Side profiles remain flat; hands are mitten/claw-like; Specialist's glasses are faint. Bodies/clothes read well at distance; still needs retopo+rigging for animation. Regenerate these three with TRELLIS.2-1024 after ZeroGPU quota reset if face fidelity matters.
