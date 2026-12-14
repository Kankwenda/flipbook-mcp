from PIL import Image, ImageColor
from .project import ROOT, path

def pixel_animation(name, frames, palette, scale=16, fps=8):
    """frames : liste d'images, chacune une liste de lignes ; 1 caractère = 1 pixel."""
    path(name)
    if not (1 <= len(frames) <= 120 and 1 <= fps <= 30 and 1 <= scale <= 32):
        raise ValueError("1-120 images, 1-30 fps, échelle 1-32")
    h = len(frames[0])
    w = len(frames[0][0]) if h else 0
    if not (1 <= w <= 64 and 1 <= h <= 64):
        raise ValueError("Grille de 1x1 à 64x64")
    colors = {k: ImageColor.getcolor(v, "RGB") for k, v in palette.items()}
    colors.setdefault(".", (255, 255, 255))
    out = []
    for rows in frames:
        if len(rows) != h or any(len(r) != w for r in rows):
            raise ValueError("Toutes les images doivent avoir la même taille")
        if any(c not in colors for r in rows for c in r):
            raise ValueError("Caractère absent de la palette")
        img = Image.new("RGB", (w, h))
        img.putdata([colors[c] for r in rows for c in r])
        out.append(img.resize((w * scale, h * scale), Image.Resampling.NEAREST))
    f = ROOT / "exports" / f"{name}.gif"
    f.parent.mkdir(exist_ok=True)
    out[0].save(f, save_all=True, append_images=out[1:], duration=round(1000 / fps), loop=0)
    return str(f)
