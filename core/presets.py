import math, wave
import numpy as np
from PIL import Image, ImageDraw
from .project import part
from .animate import keyframe
from .assets import load_image, ASSETS
from .export import render

def character(p, n, x=100, y=200, color="#1f2a44"):
    """Bonhomme avec coudes et genoux ; (x, y) = hanches, sol à y+70."""
    def add(name, parent, a, b, w):
        p["parts"][f"{n}_{name}"] = dict(image=None, keys={}, pivot=a,
            parent=f"{n}_{parent}" if parent else None,
            shapes=[dict(type="line", points=[a, b], color=color, width=w)])
    for side in "gd":
        if side == "d":
            add("corps", None, [x, y], [x, y - 60], 20)
            p["parts"][f"{n}_corps"]["shapes"].append(dict(type="ellipse",
                points=[[x - 20, y - 98], [x + 20, y - 58]], fill=color))
        parent = "corps" if side == "d" else None
        add("cuisse_" + side, parent, [x, y], [x, y + 35], 12)
        add("tibia_" + side, "cuisse_" + side, [x, y + 35], [x, y + 70], 10)
        add("bras_" + side, parent, [x, y - 50], [x, y - 22], 10)
        add("avantbras_" + side, "bras_" + side, [x, y - 22], [x, y + 4], 8)
    for limb in ("cuisse_g", "bras_g"):
        p["parts"][f"{n}_{limb}"]["parent"] = f"{n}_corps"
        p["parts"][f"{n}_{limb}"]["z"] = {"1": -1}

def walk(p, n, distance=200, cycle=16):
    """Marche vers la droite, pieds d'appui fixes (cinématique inverse)."""
    body = part(p, f"{n}_corps")
    x0, y0 = body["pivot"]
    if p["frames"] < 2:
        raise ValueError("Il faut au moins 2 images")
    v = distance / (p["frames"] - 1)
    if not 0 < v <= 20 or cycle < 4:
        raise ValueError("distance positive, 20 px par image max, cycle >= 4")
    T = min(cycle, max(4, int(96 / v)))
    for f in range(1, p["frames"] + 1):
        u = (f - 1) / T
        bx, by = v * (f - 1), 5 - 2 * abs(math.sin(2 * math.pi * u))
        keyframe(p, f"{n}_corps", f, "linear", x=bx, y=by)
        for side, off in (("g", 0), ("d", 0.5)):
            k = math.floor(u + off)
            t = max(0, (u + off - k - 0.5) * 2)
            foot = x0 + v * T * (k - off + 0.25) + v * T * t
            dx = foot - (x0 + bx)
            dy = 70 - by - 15 * math.sin(math.pi * t)
            d = min(math.hypot(dx, dy), 69.9)
            aim, bend = math.atan2(-dx, dy), math.acos(d / 70)
            keyframe(p, f"{n}_cuisse_{side}", f, "linear", rotation=math.degrees(aim - bend))
            keyframe(p, f"{n}_tibia_{side}", f, "linear", rotation=math.degrees(2 * bend))
            swing = 28 * math.cos(2 * math.pi * (u + off))
            keyframe(p, f"{n}_bras_{side}", f, "linear", rotation=swing)
            keyframe(p, f"{n}_avantbras_{side}", f, "linear", rotation=-25 + swing / 3)

def jump(p, n, start=1, end=12, height=80):
    if not 1 <= start < end - 1 and end < p["frames"]:
        raise ValueError("Images de saut invalides")
    for f, y, sy, e in ((start, 0, 0.85, "smooth"), ((start + end) // 2, -height, 1.12, "snap"),
                        (end, 0, 0.85, "linear")):
        keyframe(p, f"{n}_corps", f, e, y=y, sy=sy)
    keyframe(p, f"{n}_corps", end + 1, sy=1)

def blink(p, eyes, every=30):
    if every < 6:
        raise ValueError("every >= 6")
    for f in range(every, p["frames"], every):
        for g, sy in ((f - 2, 1), (f - 1, 0.5), (f, 0.08), (f + 1, 1)):
            keyframe(p, eyes, g, "linear", sy=sy)

def swap(p, names, choice):
    """choice[i] = indice de la partie visible à l'image i+1."""
    if len(choice) != p["frames"] or any(c not in range(len(names)) for c in choice):
        raise ValueError("Un indice valide par image est requis")
    for i, name in enumerate(names):
        part(p, name)["show"] = [f + 1 for f, c in enumerate(choice) if c == i]

def talk(p, names, start=1, end=24, hold=2):
    cycle = [1, 2, 1, 0, 2, 1, 0, 0]
    swap(p, names, [cycle[(f - start) // hold % 8] if start <= f <= end else 0
                    for f in range(1, p["frames"] + 1)])

def lipsync(p, names, filename):
    """Bouches selon le volume d'un WAV 16 bits placé dans assets/."""
    f = (ASSETS / filename).resolve()
    if not f.is_relative_to(ASSETS.resolve()) or f.stat().st_size > 10_000_000:
        raise ValueError("Fichier audio refusé")
    with wave.open(str(f)) as w:
        if w.getsampwidth() != 2:
            raise ValueError("WAV 16 bits uniquement")
        rate, ch = w.getframerate(), w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16)[::ch].astype(float)
    n = rate // p["fps"]
    vol = [np.sqrt(np.mean(data[i*n:(i+1)*n] ** 2)) if i*n < len(data) else 0
           for i in range(p["frames"])]
    top = max(vol) or 1
    swap(p, names, [0 if v < 0.12 * top else 1 if v < 0.45 * top else 2 for v in vol])
    p["audio"] = filename

def mouths(filename, x, y, w, depth=40, openings=(0, 5, 10)):
    src = load_image(filename)
    W, H = src.size
    if not (w >= 4 and w // 2 <= x < W - w // 2 and 0 <= y < H - depth):
        raise ValueError("Zone de bouche invalide")
    a, names = np.array(src), []
    for n, o in enumerate(openings):
        out = np.zeros_like(a)
        for c in range(x - w // 2, x + w // 2 + 1):
            s = o * max(0, 1 - ((c - x) / (w / 2)) ** 2)
            for r in range(depth):
                out[y + r, c] = ((45, 15, 15, 255) if r < s
                                 else a[y + round((r - s) * depth / (depth - s)), c])
        names.append(f"bouche_{n}.png")
        Image.fromarray(out).save(ASSETS / names[-1])
    return names

def sheet(p, count=6):
    n = max(1, min(count, 12, p["frames"]))
    out = Image.new("RGB", (900, 300 * ((n + 2) // 3)), "gray")
    for i in range(n):
        f = 1 + round(i * (p["frames"] - 1) / max(n - 1, 1))
        img = render(p, f)
        img.thumbnail((296, 296))
        ImageDraw.Draw(img).text((5, 5), str(f), fill="red", font_size=20)
        out.paste(img, (i % 3 * 300, i // 3 * 300))
    return out

def eyelids(filename, eyes):
    """eyes : [[x, y, largeur, hauteur], ...] au centre de chaque œil."""
    a = np.array(load_image(filename))
    r, g, b = (a[..., i].astype(int) for i in range(3))
    hair, skin_mask = b > r + 12, (r > 90) & (r > b) & (g > 60)
    yy, xx = np.ogrid[:a.shape[0], :a.shape[1]]
    names = []
    for n, level in enumerate((0, 0.55, 1)):
        out = np.zeros_like(a)
        for x, y, w, h in eyes:
            if w < 4 or h < 4:
                raise ValueError("Œil trop petit")
            near = (abs(xx - x) < w) & (abs(yy - y) < h * 1.5) & skin_mask
            if not near.any():
                raise ValueError("Peau introuvable autour de l'œil")
            eye = ((xx - x) / (w / 2)) ** 2 + ((yy - y) / (h / 2)) ** 2 <= 1
            lid = eye & (yy < y - h / 2 + level * h) & ~hair
            out[lid] = np.median(a[near], axis=0)
            if level:
                out[lid & ~np.roll(lid, -2, axis=0)] = (35, 20, 20, 255)
        names.append(f"yeux_{n}.png")
        Image.fromarray(out).save(ASSETS / names[-1])
    return names

def blink_images(p, names, every=60):
    if every < 6:
        raise ValueError("every >= 6")
    swap(p, names, [{0: 1, 1: 2, 2: 2, 3: 1}.get(f % every, 0) if f >= every else 0
                    for f in range(p["frames"])])

def speak(p, mouths, cues):
    """mouths : {forme: partie}. cues : [[image, forme], ...]."""
    shapes = list(mouths)
    if not cues or any(s not in mouths or not 1 <= f <= p["frames"] for f, s in cues):
        raise ValueError("Repère invalide")
    choice, now, when = [], 0, dict(cues)
    for f in range(1, p["frames"] + 1):
        now = shapes.index(when[f]) if f in when else now
        choice.append(now)
    swap(p, [mouths[s] for s in shapes], choice)

def onion(p, frame, step=3):
    now = render(p, frame)
    for d, a in ((-step, 0.3), (step, 0.2)):
        now = Image.blend(now, render(p, min(max(frame + d, 1), p["frames"])), a)
    return now
