import math, random
import numpy as np
from PIL import Image, ImageDraw
from .animate import pose

def wave(img, pt, frame):
    w = pt["wave"]
    a = np.array(img)
    out = a.copy()
    top = pt["pivot"][1]
    for r in range(max(0, top), a.shape[0]):
        k = min(1, (r - top) / 80)
        dx = w["amp"] * k * math.sin(r / w["length"] * 6.283 - frame * w["speed"])
        x = np.arange(a.shape[1])
        alpha = a[r, :, 3] / 255
        na = np.interp(x - dx, x, alpha, left=0, right=0)
        for c in range(3):
            v = np.interp(x - dx, x, a[r, :, c] * alpha, left=0, right=0)
            out[r, :, c] = np.clip(v / np.maximum(na, 1e-6), 0, 255)
        out[r, :, 3] = np.round(na * 255)
    return Image.fromarray(out)

def camera(p, frame, depth):
    cam = p.get("camera", {})
    s = pose(cam, frame)  # x, y = déplacement ; scale = zoom
    x, y = s["x"] * depth, s["y"] * depth
    for k in p.get("shakes", []):
        if k["start"] <= frame <= k["end"]:
            rnd = random.Random(round(frame))
            x += rnd.uniform(-k["amp"], k["amp"])
            y += rnd.uniform(-k["amp"], k["amp"])
    z = 1 + (s["scale"] - 1) * depth
    cx, cy = p["width"] / 2, p["height"] / 2
    return np.array([[z, 0, cx - z * (cx + x)], [0, z, cy - z * (cy + y)], [0, 0, 1]])

def overlay(img, p, frame):
    layer = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(layer)
    for e in p.get("effects", []):
        if not e["start"] <= frame <= e["end"]:
            continue
        t = (frame - e["start"]) / max(1, e["end"] - e["start"])
        x, y, rnd = e["x"], e["y"], random.Random(frame)
        if e["type"] == "flash":
            d.rectangle([0, 0, *img.size], fill=(255, 255, 255, round(230 * (1 - t))))
        elif e["type"] == "smoke":
            puff = random.Random(e["start"])
            for _ in range(12):
                r = puff.uniform(10, 25) * (1 + t)
                cx, cy = x + puff.uniform(-50, 50) * (1 + t), y + puff.uniform(-20, 20) - 40 * t
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(210, 210, 210, round(200 * (1 - t))))
        else:
            far = max(img.size) if e["type"] == "speed_lines" else 40 + 60 * t
            for _ in range(60 if e["type"] == "speed_lines" else 16):
                a = rnd.uniform(0, 6.283)
                near = far * rnd.uniform(0.35, 0.6)
                d.line([(x + math.cos(a) * near, y + math.sin(a) * near),
                        (x + math.cos(a) * far, y + math.sin(a) * far)], fill="white", width=3)
    img.alpha_composite(layer)
