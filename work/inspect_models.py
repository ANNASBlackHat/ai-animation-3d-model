import os, math
import numpy as np
import trimesh
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

os.makedirs("outputs/renders", exist_ok=True)

def get_faces_colors(mesh):
    """Sample texture at face UV centroid if textured, else vertex colors / gray."""
    faces = mesh.faces
    verts = mesh.vertices
    colors = np.full((len(faces),4), [180,180,180,255], dtype=float)
    vis = mesh.visual
    tex = None
    if hasattr(vis, "material"):
        tex = getattr(vis.material, "image", None) or getattr(vis.material, "baseColorTexture", None)
    if tex is not None and getattr(vis, "uv", None) is not None and tex.size[0] > 4:
        img = np.asarray(tex.convert("RGB")).astype(float)/255.0
        uv = vis.uv[faces].mean(axis=1)  # (F,2)
        h,w,_ = img.shape
        xi = np.clip((uv[:,0]*w).astype(int), 0, w-1)
        yi = np.clip(((1-uv[:,1])*h).astype(int), 0, h-1)
        colors[:,:3] = img[yi,xi]*255
        return colors
    if hasattr(vis, "vertex_colors") and vis.vertex_colors is not None:
        colors = vis.vertex_colors[faces].mean(axis=1).astype(float)
        return colors
    # face normals shading only
    n = mesh.face_normals
    shade = 140 + 100*np.abs(n[:,2])
    colors[:,:3] = shade[:,None]
    return colors

def render(mesh, name):
    verts = np.asarray(mesh.vertices, dtype=float)
    faces = mesh.faces
    colors = get_faces_colors(mesh)
    normals = np.asarray(mesh.face_normals, dtype=float)
    center = verts.mean(axis=0)
    verts = verts - center
    # scale to unit height
    ext = verts.max(axis=0)-verts.min(axis=0)
    s = 1.7/max(ext.max(),1e-9)
    verts = verts*s
    tri = verts[faces]  # F,3,3
    views = [(0,0),(90,0),(180,0),(270,0)]
    fig, axes = plt.subplots(1,4, figsize=(16,6))
    for ax,(az,el) in zip(axes, views):
        azr, elr = math.radians(az), math.radians(el)
        # rotate: first elevation about x, then azimuth about z(up)... verts axes: x right, y depth, z up (trimesh glb usually y-up; handle by using z as up if ext[2] largest else y)
        # Detect up axis: largest extent axis assumed up? For character height >> others.
        up_axis = int(np.argmax(ext))
        # Build rotation bringing up_axis to image-y, and view dir azimuth around it.
        # Permute so (right, depth, up) = axes other than up in cyclic order
        others = [i for i in range(3) if i!=up_axis]
        # order: (others[0], others[1], up)
        perm = [others[0], others[1], up_axis]
        # ensure right-handed-ish: if perm is odd permutation, flip first other
        # compute sign
        inv = 0
        p=list(perm)
        for i in range(3):
            for j in range(i+1,3):
                if p[i]>p[j]: inv+=1
        if inv%2==1:
            perm = [others[1], others[0], up_axis]
        v = tri[:,:,perm]
        n = normals[:,perm]
        # azimuth rotation about up (axis2)
        ca,sa = math.cos(azr), math.sin(azr)
        Rz = np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]])
        v = v @ Rz.T
        n = n @ Rz.T
        # image coords: x -> img x, z(up) -> img y, y -> depth (away)
        xy = v[:,:,[0,2]]
        depth = v[:,:,1].mean(axis=1)
        # light from camera-top-left in view space
        light = np.array([-0.4, -0.8, 0.6]); light/=np.linalg.norm(light)
        # normal in view: (nx, ndepth, nup) -> view vector components (x, depth, up); light defined similarly
        diff = np.clip(n @ np.array([-light[0], -light[1], light[2]]), 0, 1)
        shade = 0.55+0.45*diff
        fc = colors.copy()
        fc[:,:3] = np.clip(fc[:,:3]*shade[:,None],0,255)/255.0
        fc[:,3] = 1.0
        # backface cull-ish: skip faces facing away strongly? keep all sorted by depth (painter)
        order = np.argsort(depth)  # far (large depth?) first - test both? depth y after rot: larger = farther if camera at -y
        poly = PolyCollection(xy[order], facecolors=fc[order], edgecolors="none", linewidths=0)
        ax.add_collection(poly)
        ax.set_xlim(-0.6,0.6); ax.set_ylim(-0.95,0.95)
        ax.set_aspect("equal"); ax.set_title(f"{name} az={az}")
        ax.axis("off")
    fig.suptitle(name)
    out=f"outputs/renders/{name}.png"
    fig.savefig(out, dpi=110, bbox_inches="tight")
    plt.close(fig)
    print("rendered", out)

def stats(path, mesh):
    v=len(mesh.vertices); f=len(mesh.faces)
    ext = mesh.extents
    print(f"{path}: verts={v} faces={f} extents={np.round(ext,3)} watertight={mesh.is_watertight} vol={mesh.volume if mesh.is_watertight else 'n/a'}")
    vis=mesh.visual
    print("  visual:", type(vis).__name__, "material:", type(getattr(vis,'material',None)).__name__ if hasattr(vis,'material') else None,
          "has_uv:", getattr(vis,'uv',None) is not None)

# SF3D
m = trimesh.load("outputs/Maya_sf3d_30k.glb", force="scene")
print("SF3D scene geometries:", list(m.geometry.keys()) if hasattr(m,'geometry') else '')
mesh_sf = m.dump(concatenate=True)
stats("SF3D", mesh_sf)
render(mesh_sf, "sf3d_front_side_back")

# InstantMesh obj with texture (load via trimesh, process=False to keep uv)
mesh_im = trimesh.load("outputs/instantmesh_base/Maya_im_base.obj", process=False)
if isinstance(mesh_im, trimesh.Scene):
    mesh_im = mesh_im.dump(concatenate=True)
# trimesh OBJ loader mishandles IM texture ref (2x2) - assign real texture file
try:
    tex_img = Image.open("outputs/instantmesh_base/Maya_im_base_tex.png").convert("RGB")
    uv_old = mesh_im.visual.uv
    mesh_im.visual = trimesh.visual.TextureVisuals(uv=uv_old, image=tex_img)
    print("IM texture assigned", tex_img.size)
except Exception as e:
    print("IM texture assign failed:", e)
stats("IM-base", mesh_im)
render(mesh_im, "im_base_front_side_back")
# export GLB from IM obj (trimesh keeps texture if material present)
try:
    mesh_im.export("outputs/Maya_im_base.glb")
    print("exported outputs/Maya_im_base.glb", os.path.getsize("outputs/Maya_im_base.glb"))
except Exception as e:
    print("GLB export failed:", e)
