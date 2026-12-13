from PIL import Image, ImageDraw
from .project import part
from .animate import keyframe
from .export import render

LIMBS = ("bras_g", "jambe_g", "corps", "jambe_d", "bras_d")

def character(p, prefix, x=100, y=200, color="#1f2a44"):
    """Bonhomme articulé ; (x, y) = les hanches."""
    def line(a, b, w):
        return dict(type="line", points=[a, b], color=color, width=w)
    head = dict(type="ellipse", points=[[x-22, y-105], [x+22, y-61]], fill=color)
    shapes = {"corps": [line([x, y-65], [x, y], 20), head]}
    pivots = {"corps": [x, y]}
    for side, dx in (("g", -8), ("d", 8)):
        shapes["bras_" + side] = [line([x, y-52], [x+dx*4, y-8], 10)]
        pivots["bras_" + side] = [x, y-52]
        shapes["jambe_" + side] = [line([x, y], [x+dx*2, y+65], 12)]
        pivots["jambe_" + side] = [x, y]
    for limb in LIMBS:
        parent = None if limb == "corps" else f"{prefix}_corps"
        p["parts"][f"{prefix}_{limb}"] = dict(
            shapes=shapes[limb], image=None, parent=parent,
            pivot=pivots[limb], keys={})

def walk(p, prefix, distance=200, step=6, swing=30):
    if not 2 <= step <= 60:
        raise ValueError("step : 2 à 60")
    body = f"{prefix}_corps"
    part(p, body)
    keyframe(p, body, 1, x=0)
    keyframe(p, body, p["frames"], x=distance)
    frames = list(range(1, p["frames"] + 1, step))
    for i, f in enumerate(frames):
        a = swing if i % 2 == 0 else -swing
        for limb, sign in (("jambe_g", 1), ("jambe_d", -1),
                           ("bras_g", -1), ("bras_d", 1)):
            keyframe(p, f"{prefix}_{limb}", f, rotation=a * sign)

def jump(p, prefix, start=1, end=12, height=80):
    if not 1 <= start < end - 1 < p["frames"]:
        raise ValueError("Images de saut invalides")
    body = f"{prefix}_corps"
    for f, y in ((start, 0), ((start + end) // 2, -height), (end, 0)):
        keyframe(p, body, f, y=y)

def sheet(p, count=6):
    n = max(1, min(count, 12, p["frames"]))
    frames = [1 + round(i * (p["frames"] - 1) / max(n - 1, 1)) for i in range(n)]
    out = Image.new("RGB", (900, 300 * ((n + 2) // 3)), "gray")
    for i, f in enumerate(frames):
        img = render(p, f)
        img.thumbnail((296, 296))
        ImageDraw.Draw(img).text((5, 5), str(f), fill="red", font_size=20)
        out.paste(img, (i % 3 * 300, i // 3 * 300))
    return out

def talk(p, closed, half, opened, start=1, end=24, hold=2):
    if not (1 <= start <= end <= p["frames"] and 1 <= hold <= 12):
        raise ValueError("Images ou durée invalides")
    mouths = [part(p, m) for m in (closed, half, opened)]
    if len({closed, half, opened}) != 3:
        raise ValueError("Il faut 3 bouches différentes")
    for m in mouths:
        m["show"] = []
    cycle = [1, 2, 1, 0, 2, 1, 0, 0]
    for f in range(1, p["frames"] + 1):
        i = cycle[(f - start) // hold % len(cycle)] if start <= f <= end else 0
        mouths[i]["show"].append(f)
