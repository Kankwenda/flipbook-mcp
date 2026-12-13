import subprocess
import numpy as np
from PIL import Image
from .project import ROOT, path
from .draw import sprite
from .animate import matrix
from .assets import load_image, ASSETS
from . import effects

EXPORTS = ROOT / "exports"

def render(p, frame, sprites=None):
    size = (p["width"], p["height"])
    bg = p["background"]
    if bg.lower().endswith((".png", ".jpg", ".jpeg")):
        out = load_image(bg).resize(size)
    else:
        out = Image.new("RGBA", size, bg)
    order = sorted(p["parts"], key=lambda n: z_of(p["parts"][n], round(frame)))
    for name in order:
        pt = p["parts"][name]
        if "show" in pt and round(frame) not in pt["show"]:
            continue
        src = sprites[name] if sprites else sprite(pt, size)
        if pt.get("wave"):
            src = effects.wave(src, pt, frame)
        m = effects.camera(p, frame, pt.get("depth", 1)) @ matrix(p, name, frame)
        out.alpha_composite(src.transform(size, Image.Transform.AFFINE,
                            tuple(np.linalg.inv(m)[:2].flatten()), Image.Resampling.BICUBIC))
    effects.overlay(out, p, round(frame))
    return out.convert("RGB")

def z_of(pt, frame):
    z = pt.get("z", {})
    past = [int(k) for k in z if int(k) <= frame]
    return z[str(max(past))] if past else 0

def export(p, fmt="gif"):
    if fmt not in ("gif", "mp4"):
        raise ValueError("Format : gif ou mp4")
    path(p["name"])  # vérifie le nom
    EXPORTS.mkdir(exist_ok=True)
    size = (p["width"], p["height"])
    sprites = {n: sprite(pt, size) for n, pt in p["parts"].items()}
    def shot(i):
        if not p.get("blur", True):
            return render(p, i, sprites)
        a, b, c = (render(p, min(max(i + d, 1), p["frames"]), sprites) for d in (-0.3, 0, 0.3))
        return Image.blend(Image.blend(a, c, 0.5), b, 0.5)
    frames = [shot(i) for i in range(1, p["frames"] + 1)]
    out = EXPORTS / f"{p['name']}.{fmt}"
    note = ""
    if fmt == "mp4":
        try:
            import imageio.v2 as imageio
            import imageio_ffmpeg
            with imageio.get_writer(out, fps=p["fps"], macro_block_size=2) as w:
                for f in frames:
                    w.append_data(np.array(f))
            if p.get("audio"):
                tmp = out.with_suffix(".son.mp4")
                subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                    "-i", str(out), "-i", str(ASSETS / p["audio"]), "-c:v", "copy",
                    "-c:a", "aac", "-shortest", str(tmp)], check=True)
                tmp.replace(out)
            return str(out)
        except Exception as e:
            note = f" (MP4 impossible : {e}. GIF créé à la place)"
            out = out.with_suffix(".gif")
    frames[0].save(out, save_all=True, append_images=frames[1:],
                   duration=round(1000 / p["fps"]), loop=0)
    return str(out) + note
