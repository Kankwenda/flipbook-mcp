import random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from .project import ROOT, path
from .assets import load_image, ASSETS

FONT = ROOT / "fonts" / "DejaVuSans-Bold.ttf"
TRANSITIONS = ("cut", "flash", "fade", "blur", "shake")

def asset(name):
    f = (ASSETS / name).resolve()
    if not f.is_relative_to(ASSETS.resolve()) or not f.is_file() or f.stat().st_size > 100_000_000:
        raise ValueError(f"Fichier refusé ou absent de assets/ : {name}")
    return f

def cover(img, size, zoom, px, py):
    w, h = size
    s = max(w / img.width, h / img.height) * zoom
    cw, ch = w / s, h / s
    x, y = (img.width - cw) * px, (img.height - ch) * py
    return img.resize(size, Image.Resampling.BICUBIC, box=(x, y, x + cw, y + ch))

def caption(img, text, t, dur, color):
    """Mots qui apparaissent un à un, avec halo."""
    words = text.split()
    n = min(len(words), 1 + int(t / max(dur * 0.7, 0.1) * len(words)))
    size = img.width // 17
    font = (ImageFont.truetype(str(FONT), size) if FONT.exists()
            else ImageFont.load_default(size))
    lines = [""]
    for word in words[:n]:
        test = (lines[-1] + " " + word).strip()
        if font.getlength(test) > img.width * 0.85 and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = test
    glow = Image.new("RGBA", img.size)
    g, top = ImageDraw.Draw(glow), img.height * 0.55 - len(lines) * size * 0.6
    spots = [(img.width / 2, top + i * size * 1.2) for i in range(len(lines))]
    for xy, line in zip(spots, lines):
        g.text(xy, line, font=font, fill=color, anchor="mm", stroke_width=size // 6)
    glow = glow.filter(ImageFilter.GaussianBlur(size / 4))
    img.paste(glow, (0, 0), glow)
    d = ImageDraw.Draw(img)
    for xy, line in zip(spots, lines):
        d.text(xy, line, font=font, fill="white", anchor="mm")

def vignette(size):
    y, x = np.ogrid[-1:1:size[1] * 1j, -1:1:size[0] * 1j]
    return np.clip(1.15 - 0.4 * (x * x + y * y), 0, 1)[..., None]

def frames(shot, size, fps, mask):
    import imageio.v2 as imageio
    name, dur = shot["file"], shot["duration"]
    f, clip, still = asset(name), None, None
    if name.lower().endswith((".mp4", ".mov", ".webm")):
        clip = imageio.get_reader(f)
        rate = clip.get_meta_data()["fps"]
    else:
        still = load_image(name).convert("RGB")
    z0, z1 = shot.get("zoom", [1.0, 1.08])
    px, py = shot.get("focus", [0.5, 0.5])
    last = None
    for i in range(round(dur * fps)):
        t = i / fps
        if clip:
            try:
                last = Image.fromarray(clip.get_data(int((shot.get("from", 0) + t) * rate))).convert("RGB")
            except IndexError:
                pass  # clip trop court : dernière image tenue
            if last is None:
                raise ValueError(f"Début hors du clip : {name}")
        k = t / dur
        img = cover(last if clip else still, size, z0 + (z1 - z0) * k * k * (3 - 2 * k), px, py)
        img = ImageEnhance.Color(img).enhance(shot.get("saturation", 0.85))
        img = Image.fromarray((np.asarray(img) * mask).astype(np.uint8))
        e = max(0, 1 - t / 0.25)  # force de la transition d'entrée
        kind = shot.get("transition", "cut")
        if e and kind == "flash":
            img = Image.blend(img, Image.new("RGB", size, "white"), e)
        elif e and kind == "fade":
            img = Image.blend(img, Image.new("RGB", size), e)
        elif e and kind == "blur":
            img = img.filter(ImageFilter.GaussianBlur(18 * e))
        elif e and kind == "shake":
            r = random.Random(i)
            img = cover(img, size, 1 + 0.1 * e, r.random(), r.random())
        if shot.get("text"):
            caption(img, shot["text"], t, dur, shot.get("glow", "#ff3b30"))
        yield np.asarray(img)

def montage(name, shots, width=720, height=720, fps=30, audio=None):
    import imageio.v2 as imageio
    import imageio_ffmpeg
    path(name)  # vérifie le nom
    if not (64 <= width <= 1080 and 64 <= height <= 1920 and width % 2 == height % 2 == 0
            and 10 <= fps <= 60):
        raise ValueError("Dimensions paires (64-1080 x 64-1920), 10-60 fps")
    if not 1 <= len(shots) <= 80:
        raise ValueError("1 à 80 plans")
    for s in shots:
        asset(s["file"])
        if not 0.1 <= s["duration"] <= 30 or s.get("transition", "cut") not in TRANSITIONS:
            raise ValueError("Durée 0.1-30 s ; transition : " + ", ".join(TRANSITIONS))
        if not all(1 <= z <= 4 for z in s.get("zoom", [1, 1])) or not all(0 <= c <= 1 for c in s.get("focus", [0, 0])):
            raise ValueError("zoom 1-4, focus 0-1")
    if sum(s["duration"] for s in shots) > 90:
        raise ValueError("90 secondes maximum")
    sound = asset(audio) if audio else None
    out = ROOT / "exports" / f"{name}.mp4"
    out.parent.mkdir(exist_ok=True)
    mask = vignette((width, height))
    with imageio.get_writer(out, fps=fps, macro_block_size=2) as w:
        for s in shots:
            for frame in frames(s, (width, height), fps, mask):
                w.append_data(frame)
    if sound:
        tmp = out.with_suffix(".son.mp4")
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(out),
            "-i", str(sound), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
            "-af", "apad", "-shortest", str(tmp)], check=True)
        tmp.replace(out)
    return str(out)
