import os
from PIL import Image, ImageDraw, ImageFont

os.makedirs("outputs/comparisons", exist_ok=True)
H = 900
LABEL_H = 64
PAD = 18

def load_font(size=34):
    for p in ["/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf"]:
        if os.path.exists(p):
            try: return ImageFont.truetype(p, size)
            except Exception: pass
    return ImageFont.load_default()

FONT = load_font(36); FONT_SM = load_font(28)

def trim(im):
    g = im.convert("L")
    mask = g.point(lambda v: 255 if v < 248 else 0)
    bbox = mask.getbbox()
    if bbox:
        pad = 12
        im = im.crop((max(0,bbox[0]-pad), max(0,bbox[1]-pad),
                      min(im.width,bbox[2]+pad), min(im.height,bbox[3]+pad)))
    return im

def fit(im):
    s = H / im.height
    return im.resize((max(1,int(im.width*s)), H), Image.LANCZOS)

def orig(name):
    return fit(Image.open(f"character/{name}.jpeg").convert("RGB"))

def clean(path):
    return fit(trim(Image.open(path).convert("RGB")))

def compose(panels, labels, out, title=None):
    total_w = sum(p.width for p in panels) + PAD*(len(panels)+1)
    title_h = 72 if title else 0
    canvas = Image.new("RGB", (total_w, title_h+LABEL_H+H+PAD*2), "white")
    d = ImageDraw.Draw(canvas)
    y = PAD
    if title:
        d.text((PAD, y+6), title, fill="black", font=FONT); y += title_h
    x = PAD
    for p, lab in zip(panels, labels):
        canvas.paste(p, (x, y))
        tw = d.textlength(lab, font=FONT_SM)
        d.text((x+(p.width-tw)/2, y+H+10), lab, fill="black", font=FONT_SM)
        x += p.width + PAD
    canvas.save(out)
    print("saved", out, canvas.size)

for name, tag in [("Maya","Maya_sf3d"),("Troy","Troy_sf3d"),
                  ("Albert-Einstein","Einstein_sf3d"),("Specialist","Specialist_sf3d")]:
    compose([orig(name),
             clean(f"outputs/renders/clean/{tag}_front.png"),
             clean(f"outputs/renders/clean/{tag}_back.png")],
            ["Original", "3D — SF3D front", "3D — SF3D back"],
            f"outputs/comparisons/{name}_original_vs_sf3d.png",
            title=f"{name}: original image vs Stable Fast 3D result")

compose([orig("Maya"),
         clean("outputs/renders/clean/Maya_sf3d_front.png"),
         clean("outputs/renders/clean/Maya_im_front.png"),
         clean("outputs/renders/clean/Maya_trellis2_front.png")],
        ["Original", "Stable Fast 3D", "InstantMesh-base", "TRELLIS.2 (1024)"],
        "outputs/comparisons/Maya_models_faceoff.png",
        title="Maya: same input, three models (front view)")

compose([orig("Maya"),
         clean("outputs/renders/clean/Maya_trellis2_front.png"),
         clean("outputs/renders/clean/Maya_trellis2_back.png")],
        ["Original", "TRELLIS.2 front", "TRELLIS.2 back"],
        "outputs/comparisons/Maya_original_vs_trellis2.png",
        title="Maya: original vs TRELLIS.2 (1024)")
print("COMPARISONS2_DONE")
