import numpy as np
from PIL import Image
from .project import ROOT, path
from .draw import sprite
from .animate import matrix
from .assets import load_image

EXPORTS = ROOT / "exports"

def render(p, frame, sprites=None):
    size = (p["width"], p["height"])
    bg = p["background"]
    if bg.lower().endswith((".png", ".jpg", ".jpeg")):
        out = load_image(bg).resize(size)
    else:
        out = Image.new("RGBA", size, bg)
    for name, pt in p["parts"].items():  # ordre de création = ordre des calques
        if "show" in pt and frame not in pt["show"]:
            continue
        src = sprites[name] if sprites else sprite(pt, size)
        inv = np.linalg.inv(matrix(p, name, frame))
        out.alpha_composite(src.transform(size, Image.Transform.AFFINE,
                            tuple(inv[:2].flatten()), Image.Resampling.BICUBIC))
    return out.convert("RGB")

def export(p, fmt="gif"):
    if fmt not in ("gif", "mp4"):
        raise ValueError("Format : gif ou mp4")
    path(p["name"])  # vérifie le nom
    EXPORTS.mkdir(exist_ok=True)
    size = (p["width"], p["height"])
    sprites = {n: sprite(pt, size) for n, pt in p["parts"].items()}
    frames = [render(p, i, sprites) for i in range(1, p["frames"] + 1)]
    out = EXPORTS / f"{p['name']}.{fmt}"
    note = ""
    if fmt == "mp4":
        try:
            import imageio.v2 as imageio
            with imageio.get_writer(out, fps=p["fps"], macro_block_size=2) as w:
                for f in frames:
                    w.append_data(np.array(f))
            return str(out)
        except Exception as e:
            note = f" (MP4 impossible : {e}. GIF créé à la place)"
            out = out.with_suffix(".gif")
    frames[0].save(out, save_all=True, append_images=frames[1:],
                   duration=round(1000 / p["fps"]), loop=0)
    return str(out) + note
