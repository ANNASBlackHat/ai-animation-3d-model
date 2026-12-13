import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

os.makedirs("outputs/comparisons", exist_ok=True)
H = 900           # panel height
LABEL_H = 64
PAD = 18

def load_font(size=34):
    for p in ["/System/Library/Fonts/Supplemental/Arial.ttf",
              "/System/Library/Fonts/Helvetica.ttc",
              "/Library/Fonts/Arial.ttf"]:
        if os.path.exists(p):
            try: return ImageFont.truetype(p, size)
            except Exception: pass
    return ImageFont.load_default()

FONT = load_font(36)
FONT_SM = load_font(28)

def trim(im):
    """Trim near-white borders, return cropped."""
    g = im.convert("L")
    # mask of non-white pixels
    mask = g.point(lambda v: 255 if v < 248 else 0)
    bbox = mask.getbbox()
    if bbox:
        pad = 12
        x0 = max(0, bbox[0]-pad); y0 = max(0, bbox[1]-pad)
        x1 = min(im.width, bbox[2]+pad); y1 = min(im.height, bbox[3]+pad)
        im = im.crop((x0, y0, x1, y1))
    return im

def panel_from_render(render_path, panel_idx):
    im = Image.open(render_path).convert("RGB")
    w, h = im.size
    x0 = w * panel_idx // 4
    x1 = w * (panel_idx + 1) // 4
    panel = im.crop((x0, int(h*0.13), x1, h))  # drop title
    return trim(panel)

def fit_height(im, target_h):
    scale = target_h / im.height
    return im.resize((max(1,int(im.width*scale)), target_h), Image.LANCZOS)

def original_panel(name):
    im = Image.open(f"character/{name}.jpeg").convert("RGB")
    return fit_height(im, H)

def render_panel(path, idx):
    return fit_height(panel_from_render(path, idx), H)

def compose(panels, labels, out_path, title=None):
    # panels: list of PIL images already height H
    widths = [p.width for p in panels]
    total_w = sum(widths) + PAD*(len(panels)+1)
    title_h = 72 if title else 0
    total_h = title_h + LABEL_H + H + PAD*2
    canvas = Image.new("RGB", (total_w, total_h), "white")
    d = ImageDraw.Draw(canvas)
    y = PAD
    if title:
        d.text((PAD, y+6), title, fill="black", font=FONT)
        y += title_h
    x = PAD
    for p, lab in zip(panels, labels):
        canvas.paste(p, (x, y))
        # centered label below
        tw = d.textlength(lab, font=FONT_SM)
        d.text((x + (p.width-tw)/2, y+H+10), lab, fill="black", font=FONT_SM)
        x += p.width + PAD
    canvas.save(out_path)
    print("saved", out_path, canvas.size)
    return out_path

SF = {n: f"outputs/renders/{n}_sf3d_front_side_back.png" for n in
      ["Troy", "Albert-Einstein", "Specialist"]}
SF["Maya"] = "outputs/renders/sf3d_front_side_back.png"

# Per-character: Original | SF3D front (panel3) | SF3D back (panel1)
for name in ["Maya", "Troy", "Albert-Einstein", "Specialist"]:
    compose(
        [original_panel(name),
         render_panel(SF[name], 3),
         render_panel(SF[name], 1)],
        ["Original", "3D — SF3D front", "3D — SF3D back"],
        f"outputs/comparisons/{name}_original_vs_sf3d.png",
        title=f"{name}: original image vs Stable Fast 3D result",
    )

# Maya multi-model strip
compose(
    [original_panel("Maya"),
     render_panel("outputs/renders/sf3d_front_side_back.png", 3),
     render_panel("outputs/renders/im_base_front_side_back.png", 1),
     render_panel("outputs/renders/trellis2_1024_front_side_back.png", 1)],
    ["Original", "Stable Fast 3D", "InstantMesh-base", "TRELLIS.2 (1024)"],
    "outputs/comparisons/Maya_models_faceoff.png",
    title="Maya: same input, three models (front view)",
)

# Maya TRELLIS.2 front+back detail strip
compose(
    [original_panel("Maya"),
     render_panel("outputs/renders/trellis2_1024_front_side_back.png", 1),
     render_panel("outputs/renders/trellis2_1024_front_side_back.png", 3)],
    ["Original", "TRELLIS.2 front", "TRELLIS.2 back"],
    "outputs/comparisons/Maya_original_vs_trellis2.png",
    title="Maya: original vs TRELLIS.2 (1024)",
)
print("COMPARISONS_DONE")
