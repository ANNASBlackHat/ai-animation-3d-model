# Rigging experiment — Maya (2026-12-14)

Subject: `Maya_direct3d100k_ultratex25.glb` (Direct3D-refined @1024 decimated to 100k faces + UltraTex texture).
Hardware: free Colab T4 (14.56 GiB), Python 3.11 venv, torch 2.4.0+cu121.

## UniRig (VAST-AI-Research/UniRig)

- Install: `spconv-cu121` + torch_scatter/cluster wheels OK; `flash_attn` excluded.
- **Skeleton prediction: WORKS** after two patches — `flash: False` + SDPA in configs,
  and guarding the hard `flash_attn` import in `unirig_skin.py` (the loader imports both
  models). 72s, output `Maya_unirig_skeleton.fbx`: **52 bones** in normalized space
  (spine chain, clavicle/elbow/wrist arms, 4 finger chains per hand, hip/knee/ankle legs).
  Joint positions are anatomically plausible in normalized coordinates.
- **Skinning: BLOCKED.** The skin checkpoint's cross-attention uses FlashAttention's `MHA`
  module (`Wq/Wkv/out_proj`). FlashAttention kernels require SM80+; T4 is SM75, so they
  cannot run even if installed. Substituting `nn.MultiheadAttention` loads with hundreds of
  missing/unexpected keys (attention weights random) — invalid output, and the run wrote
  no file. Proper fix would be remapping MHA weights into SDPA parameters (not attempted:
  parameter layout + head-split semantics need verification against the checkpoint).
- SkinTokens (successor): requires **≥14 GB VRAM** (T4 has 14.56 GiB — borderline) and
  also installs `flash-attn`; its official HF Space requests a 450s ZeroGPU duration,
  above the free-tier cap (`AppError: The requested GPU duration (450s) is larger than
  the maximum allowed` — same wall as TRELLIS.2; quota balance was not the issue).

## Scripted Blender rig (fallback actually delivered)

`work/blender_rig_maya.py` (bpy 4.2 headless): 21-bone humanoid template
(hips/chest/neck/head, shoulder/elbow/wrist/hand ×2, hip/knee/ankle/foot ×2), joints fitted
to mesh bounds; weights = closest-segment with inverse-square-distance falloff over top-4,
side-restricted (no cross-body bleed), hard regions: head zone → `head`, shoe zone → `foot.*`.
Exported `outputs/Maya_blender_rigged_v2.glb` (7.5MB, 21 GLB joints, UV/texture preserved).
(Note: bpy process segfaults on exit after writing files — EGL teardown, harmless.)

Pose tests (`outputs/posetests/` v1, `outputs/posetests_v2/` v2):

| Pose | v1 | v2 |
|---|---|---|
| Arm raise R | Arm folded sideways into torso (wrong axis) | ✅ Arm raises overhead, sleeve follows |
| Elbow bend | Broken fold | ⚠️ Works, minor sleeve stretch |
| Head turn | — | ✅ Turns; face texture smears slightly at cheek (weight bleed) |
| Leg lift R | Leg bends backward, skin stretch | ❌ Still wrong: shin stays vertical, pants bunch at knee — knee/ankle axis or segment weights wrong |
| Crouch | Shoes detached from legs | ❌ Shoes stay planted while shins lift through pants — ankle/foot weights wrong |

Fixes applied after v1: local-axis (quaternion) pose rotation instead of world Euler,
side-restricted candidates, squared falloff + distance window, shoes hard-bound to feet.
Remaining known defects: **leg chain axis/weights** (knee bend direction, shin-to-foot
transition) and minor head/neck bleed. Needs joint-position inspection + axis sign flips
per leg bone; the arm/head paths are sound.

## Verdict

- UniRig skeleton: usable, but skinning needs FlashAttention-class hardware (A10G+/Ampere)
  or an MHA→SDPA weight remap (possible follow-up; ~1–2h careful work).
- Scripted Blender rig: arms/head pass; legs need one more debugging pass.
- Neither is animation-ready yet; retargeting/animation not attempted.
- Recommended next: fix leg axes in the Blender rig (fastest win), or run SkinTokens/UniRig
  skinning on a non-T4 GPU if available.
