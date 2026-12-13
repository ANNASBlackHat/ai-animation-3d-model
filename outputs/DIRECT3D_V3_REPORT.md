# Direct3D-V3 on free Colab — run report (2026-12-13)

Pipeline per agent brief: **TRELLIS.2 coarse geometry → Direct3D-V3 refine**, ComfyUI headless
via API on a free Colab T4. Test image: `character/Maya.jpeg` square-padded to 1344²
(`work/prepped/Maya_square.png`), seed 42 throughout.

![Coarse vs refined](comparisons/Maya_direct3d_coarse_vs_refined.png)

## Verdict

**All stages ran on the free T4, including 1536.** Refinement visibly removes the coarse
mesh's topographic contour ripples and produces smooth surfaces with crisp glasses rings,
pupil bumps, nose, lips and hair grooves (untextured geometry only — no colour/photo detail
is carried into the refine stage; a clay/normal render as the refine image is the documented
way to get finer detail than a colour photo).

## Hardware (measured at runtime)

| | |
|---|---|
| GPU | Tesla T4, 15.64 GB detected (14.56 GiB usable) |
| RAM | 13.6 GB (sysconf) / 12,975 MB (`free`) |
| Disk | 113 GB avail on `/content` |
| CPU | 2 cores |
| Software | Python 3.13.18, torch 2.14.1+cu130 (Colab system), **ComfyUI 0.48.0** (git `6fe8a34`), frontend 1.61.17, workflow-templates 0.11.134, comfy-kitchen 0.2.43, aimdo 0.6.2; pytorch (SDPA) attention — `--use-ck-attention` **not** used |

## Downloads (stage-gated, ~13.7 GB total)

| File | Size | Source |
|---|---|---|
| `trellis_2_int8_convrot.safetensors` | 5.25 GB | Comfy-Org/TRELLIS.2 |
| `trellis_2_shape_vae_bf16.safetensors` | 1.10 GB | Comfy-Org/TRELLIS.2 (same file also in Pixal3D repo) |
| `dino_v3_L_naf_fp32.safetensors` | 1.22 GB | Comfy-Org/Pixal3D `clip_vision/` (per workflow-template metadata) |
| `birefnet.safetensors` | 0.44 GB | Comfy-Org/BiRefNet |
| `direct3d_v3_512_int8_convrot.safetensors` | 1.35 GB | Comfy-Org/Direct3D-v3 |
| `direct3d_v3_1024_int8_convrot.safetensors` | 1.35 GB | Comfy-Org/Direct3D-v3 |
| `direct3d_v3_1536_int8_convrot.safetensors` | 1.35 GB | Comfy-Org/Direct3D-v3 (optional stage only) |
| `dino_v3_vit_h_bf16.safetensors` | 1.68 GB | Comfy-Org/Direct3D-v3 |

Not downloaded (geometry-only path): TRELLIS.2 texture VAE, Pixal3D/MoGe branch files.
ComfyUI repo clone + pip requirements ~1 min (system torch reused).

## Stage results (measured; peak VRAM sampled via `nvidia-smi` every 2s, RAM = 13,600MB − MemAvailable estimate)

| Stage | Settings | Wall | Peak VRAM | Peak RAM used | Output GLB |
|---|---|---|---|---|---|
| TRELLIS.2 coarse | structure 12 steps + shape 20 steps, CFG 7.5 (template chain: CFGOverride/RescaleCFG/ModelSamplingSD3(5)), structure decode grid **32**, texture stage skipped | **90 s** (server 88.15s) | **6,087 MB** | ~9,420 MB | `Maya_trellis2_coarse_geometry.glb` 25 MB — 689,031 v / 1,493,130 f |
| Direct3D refine 512→1024 | Conditioning@512 → sample 15 steps CFG 4 → Upsample@1024 → sample 15/4, denoise 1.0, euler/normal | **225 s** (server 221.69s) | **7,879 MB** | ~10,243 MB | 512: `Maya_direct3d_refined512.glb` 25 MB — 725,001 v / 1,478,256 f · 1024: `Maya_direct3d_refined1024.glb` 116 MB — 3,359,964 v / 6,806,002 f |
| Direct3D 1536 (fresh session) | Conditioning@1024 → sample 15/4 → Upsample@1536 → sample 15/4 (~34.5 s/it) | **717 s** (server 11:54) | **10,607 MB** | ~9,982 MB (MemAvailable dipped to ~3.6 GB) | `Maya_direct3d_refined1536.glb` 208 MB — 6,011,746 v / 12,202,064 f |

Notes:
- 1536 was attempted because 1024 left ~7.7 GB VRAM spare; RAM was the tight constraint and it **fit** (no OOM).
- Visually, 1536 ≈ 1024 at character scale (rendered here from a 250k-face decimation for preview); its value is micro-surface detail in the full mesh, at 54× the coarse mesh's face count.
- Refined meshes are **untextured** (brief scope). Full-res 1024/1536 GLBs exceed GitHub's 100 MB file limit, so the repo carries 250k-face previews (`*_preview250k.glb`, ~5 MB) and the full GLBs are kept locally / reproducible from the notebook.

## Failures encountered (verbatim)

1. **First 1536 attempt — session lost before submission:**
   `[colab] Upload failed: File or directory not found: /content/wf_direct3d_1536.json` followed by
   `[colab] Session 'bench3d' appears to be lost (404/401). Cleaning up.`
   (Runtime had been alive ~1h+ through coarse+refine; cause not distinguishable from here — expiry vs RAM pressure. Recovered by re-provisioning a fresh T4 and running 1536 only; coarse GLB was already downloaded locally.)
2. **Coarse GLB (25 MB) upload to the fresh VM timed out twice:**
   `Upload failed: ('Connection aborted.', TimeoutError('The write operation timed out'))`
   Resolved by transferring in 5 MB chunks and reassembling; sha256 `82b6caf4…fa108126` matched on both ends.
3. No ComfyUI/workflow errors in the successful runs (`node_errors={}` on all three stages; Direct3D/TRELLIS.2 nodes confirmed present in `/object_info` before submitting — node names were not guessed).

## Deliverables

- Notebook: [`notebooks/Direct3D-V3_free_Colab.ipynb`](../notebooks/Direct3D-V3_free_Colab.ipynb) (fresh-runtime repro: checks → install → downloads → coarse → free → refine → optional 1536)
- GLBs: coarse + refined512 in-repo; refined1024/1536 full-res local + 250k previews in-repo (`outputs/Maya_direct3d_*`)
- Workflows/scripts: `work/workflow_trellis_coarse.py`, `work/workflow_direct3d_refine.py`, `work/workflow_direct3d_1536.py`, `work/run_prompt.py`, `work/install_comfyui.sh`, `work/download_models.sh`
- Exact ComfyUI version above; server started as `python3 main.py --listen 127.0.0.1 --port 8188 --preview-method none` (no `--use-ck-attention`)

## Addendum — decimation to 100k + texturing tests (2026-12-13, later session)

The 6.8M-face refined mesh is far too heavy for animation. Decimated locally
(fast-simplification quadric, original kept untouched):
`Maya_direct3d_refined1024_100k.glb` — **46,150 verts / 100,000 faces, 1.94MB**.
Face/glasses/hair features survive; facets show under flat shading (smooth normals in a
real viewer look cleaner).

### TRELLIS.2 voxel-colour transfer onto the refined mesh — partial failure

Single ComfyUI graph: regenerated TRELLIS.2 shape+texture, then (a) `PaintMesh` and
(b) `UnwrapMesh → BakeTextureFromVoxel(reference=dense TRELLIS shape) → ApplyTextureToMesh`
onto the decimated refined mesh (`work/workflow_texture_transfer.py`).

- **PaintMesh:** saved, but vertex-colour stats show most vertices near-black
  (hoodie-region median RGB ≈ (0.003, 0.026, 0.020)); only sparse speckles landed.
  Rendered result: black hoodie, red-speckled sleeves. **Transfer does not align.**
- **BakeTextureFromVoxel:** saved (`Maya_direct3d100k_textured.glb`, local only), colours in
  the right regions (dark-teal hoodie, dark pants, white shoes) but ~2 stops too dark,
  crackle-speckled, with skin patches bleeding through sleeves/back.
- Unwrap failures on T4 (both segmenters): `pec` and `adaptive` both die in LSCM
  parameterisation with `torch.AcceleratorError: CUDA error: no kernel image is available
  for execution on the device` (the `adaptive` path still calls the GPU LSCM solver).
  Workaround used: patch that one call site in our VM copy of
  `nodes_mesh_postprocess.py:3075` to CPU (`device="cpu"`), restart, rerun — bake then
  completed (unwrap 489.5s CPU; total prompt 620s, peak VRAM 10,057MB).

Verdict: TRELLIS.2's texture stage is built around its own shape latent/voxel frame and
does **not** cleanly fit the refined mesh. The other agent's scepticism was correct.

### UltraTex (PixelArtistry / MostAadTech modular nodes) — works on Linux Colab with patches

Author states Linux is **untested** (Windows/RTX 5080, 48GB RAM). On this T4/13.6GB VM:

- `install_ultratex_linux.sh` completed (pinned node packs, SHA-checked models ~12.4GB:
  FLUX.2 klein 9B Q4_0 GGUF 5.2GB, Qwen3-8B Q6_K 6.3GB, flux2 VAE, LoRA, decoder).
  Note FLUX.2 klein base is under the **FLUX Non-Commercial License**.
- Failure 1: `RuntimeError: UltraTex xatlas unwrap requested but xatlas is unavailable: No module named 'xatlas'` → `pip install xatlas`.
- Failure 2: prepare-stage moderngl render → `Exception: (standalone) XOpenDisplay: cannot open display` → ran server under `Xvfb :99`.
- Failure 3: sparse sampling → `RuntimeError: UltraTex sparse backend unavailable: OutOfResources: out of resource: shared memory, Required: 98304, Hardware limit: 65536` (T4 SM75 cap) → patched the two hardcoded `"sparse"` args in `simple.py:592,625` to `"dense_debug"`.
- **Success (4 steps, 6 views @1024, 2048 bake, xatlas unwrap):** server prompt 360.20s,
  bake 2.76s, coverage 33.8% surface / 65.8% texels completed → `Maya_direct3d100k_ultratex.glb` (5.5MB, 101,058 v / 100,000 f).
- **Success (25 steps, cached prepare):** wall 430s, peak VRAM 12,961MB, peak RAM ≈11,785MB
  → `Maya_direct3d100k_ultratex25.glb`. Visually near-identical to 4-step at character scale.

Result vs TRELLIS.2 Space GLB (see `comparisons/Maya_space_vs_direct3d_ultratex.png`):
UltraTex correctly colours front *and* back (bright teal, clean pants, covered back hair —
the Space GLB has a skin slit in its back hair), with smoother refined geometry; its front
face/skin texture is grainier and glasses thinner than the Space GLB's native texture.
**Usable character at ~100k faces: yes — refined geometry + UltraTex is the best complete
local result; still needs retopo cleanup + rigging.**

## Caveats

- Free-tier Colab FAQ prohibits remote shells / interacting *primarily* via a web UI on free
  runtimes; this run drove everything programmatically from notebook code (headless server +
  localhost API), with no interactive ComfyUI web-UI use.
- Direct3D-V3/TRELLIS.2 weights MIT per brief; the DINOv3 image encoders are under Meta's
  DINOv3 License — review before commercial use.
- Meshes are dense surface-nets output: not watertight-checked, not retopologized, not rigged.
