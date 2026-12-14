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
        def place(mat):
            return src.transform(size, Image.Transform.AFFINE,
                                 tuple(np.linalg.inv(mat)[:2].flatten()), Image.Resampling.BICUBIC)
        for k in range(pt.get("trail", 0), 0, -1):  # traînées
            past = max(1, frame - 0.7 * k)
            ghost = place(effects.camera(p, past, pt.get("depth", 1)) @ matrix(p, name, past))
            ghost.putalpha(ghost.getchannel("A").point(lambda v: v // (k + 2)))
            out.alpha_composite(ghost)
        out.alpha_composite(place(m))
    effects.overlay(out, p, round(frame))
    n = p.get("pixel", 1)
    if n > 1:
        small = out.resize((max(1, size[0] // n), max(1, size[1] // n)), Image.Resampling.BOX)
        out = small.resize(size, Image.Resampling.NEAREST)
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
    def moving(i):
        lo, hi = max(i - 0.25, 1), min(i + 0.25, p["frames"])
        return any(not np.allclose(matrix(p, n, lo), matrix(p, n, hi), atol=0.02)
                   for n in p["parts"]) or bool(p.get("camera"))
    def shot(i):
        if not p.get("blur", True) or not moving(i):
            return render(p, i, sprites)
        for k, d in enumerate((-0.25, -0.125, 0, 0.125, 0.25)):
            img = render(p, min(max(i + d, 1), p["frames"]), sprites)
            acc = img if k == 0 else Image.blend(acc, img, 1 / (k + 1))
        return acc
    if fmt == "gif" and size[0] * size[1] * p["frames"] > 80_000_000:
        raise ValueError("GIF trop grand : utilise mp4 ou réduis le projet")
    frames = (shot(i) for i in range(1, p["frames"] + 1))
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
                sound = (ASSETS / p["audio"]).resolve()
                if not sound.is_relative_to(ASSETS.resolve()):
                    raise ValueError("Audio hors de assets/")
                tmp = out.with_suffix(".son.mp4")
                subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                    "-i", str(out), "-i", str(sound), "-c:v", "copy",
                    "-c:a", "aac", "-af", "apad", "-shortest", str(tmp)], check=True)
                tmp.replace(out)
            return str(out)
        except Exception as e:
            note = f" (MP4 impossible : {e}. GIF créé à la place)"
            out = out.with_suffix(".gif")
    if fmt == "mp4" and size[0] * size[1] * p["frames"] > 80_000_000:
        raise ValueError("MP4 impossible et projet trop grand pour un GIF")
    ms = lambda i: round(i * 100 / p["fps"]) * 10
    frames = (shot(i) for i in range(1, p["frames"] + 1))
    next(frames).save(out, save_all=True, append_images=frames, loop=0,
                      duration=[ms(i + 1) - ms(i) for i in range(p["frames"])])
    return str(out) + note
