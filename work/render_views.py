import os, math, sys
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

# reuse get_faces_colors from inspect_models.py
src = open("work/inspect_models.py").read().split("def render(")[0]
exec(src.split("os.makedirs")[0] + "\n" + src.split("def get_faces_colors")[1].join(["def get_faces_colors", ""]) if False else src)

def render_one(mesh, az_deg, out_path, figsize=(5,7), dpi=150):
    verts = np.asarray(mesh.vertices, dtype=float)
    faces = mesh.faces
    colors = get_faces_colors(mesh)
    normals = np.asarray(mesh.face_normals, dtype=float)
    center = verts.mean(axis=0)
    verts = verts - center
    ext = verts.max(axis=0) - verts.min(axis=0)
    s = 1.7 / max(ext.max(), 1e-9)
    verts = verts * s
    tri = verts[faces]
    up_axis = int(np.argmax(ext))
    others = [i for i in range(3) if i != up_axis]
    perm = [others[0], others[1], up_axis]
    inv = 0; p = list(perm)
    for i in range(3):
        for j in range(i+1, 3):
            if p[i] > p[j]: inv += 1
    if inv % 2 == 1:
        perm = [others[1], others[0], up_axis]
    v = tri[:, :, perm]
    n = normals[:, perm]
    azr = math.radians(az_deg)
    ca, sa = math.cos(azr), math.sin(azr)
    Rz = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])
    v = v @ Rz.T
    n = n @ Rz.T
    xy = v[:, :, [0, 2]]
    depth = v[:, :, 1].mean(axis=1)
    light = np.array([-0.4, -0.8, 0.6]); light /= np.linalg.norm(light)
    diff = np.clip(n @ np.array([-light[0], -light[1], light[2]]), 0, 1)
    shade = 0.55 + 0.45 * diff
    fc = colors.copy()
    fc[:, :3] = np.clip(fc[:, :3] * shade[:, None], 0, 255) / 255.0
    fc[:, 3] = 1.0
    order = np.argsort(depth)
    fig, ax = plt.subplots(figsize=figsize)
    poly = PolyCollection(xy[order], facecolors=fc[order], edgecolors="none", linewidths=0)
    ax.add_collection(poly)
    ax.set_xlim(-0.62, 0.62); ax.set_ylim(-0.98, 0.98)
    ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)
    print("rendered", out_path, flush=True)

def load_mesh(path):
    m = trimesh.load(path, force="scene")
    return m.dump(concatenate=True)

if __name__ == "__main__":
    os.makedirs("outputs/renders/clean", exist_ok=True)
    # Front azimuths determined empirically from earlier renders:
    # SF3D GLBs: front=270, back=90. TRELLIS/IM Maya: front=90, back=270.
    jobs = [
        ("outputs/Maya_sf3d_30k.glb", "Maya_sf3d", [(270, "front"), (90, "back")]),
        ("outputs/Troy_sf3d_30k.glb", "Troy_sf3d", [(270, "front"), (90, "back")]),
        ("outputs/Albert-Einstein_sf3d_30k.glb", "Einstein_sf3d", [(270, "front"), (90, "back")]),
        ("outputs/Specialist_sf3d_30k.glb", "Specialist_sf3d", [(270, "front"), (90, "back")]),
        ("outputs/Maya_trellis2_mirror1024.glb", "Maya_trellis2", [(90, "front"), (270, "back")]),
        ("outputs/Maya_im_base.glb", "Maya_im", [(90, "front")]),
    ]
    for path, tag, views in jobs:
        mesh = load_mesh(path)
        # IM glb exported earlier may lack texture; check via colors fallback in get_faces_colors
        for az, vname in views:
            render_one(mesh, az, f"outputs/renders/clean/{tag}_{vname}.png")
    print("CLEAN_VIEWS_DONE")
