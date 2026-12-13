import math
import numpy as np
from .project import part

REST = dict(x=0, y=0, rotation=0, scale=1, sx=1, sy=1)
EASES = dict(
    linear=lambda t: t,
    smooth=lambda t: t * t * (3 - 2 * t),
    snap=lambda t: 1 - (1 - t) ** 4,
    bounce=lambda t: 1 - abs(math.cos(t * math.pi * 2.5)) * (1 - t) ** 2)

def pose(keys, frame):
    if not keys:
        return dict(REST)
    ks = sorted(map(int, keys))
    a = max((k for k in ks if k <= frame), default=ks[0])
    b = min((k for k in ks if k >= frame), default=ks[-1])
    A, B = keys[str(a)], keys[str(b)]
    t = 0 if a == b else (frame - a) / (b - a)
    if a != b and B.get("ease") == "flow":
        return flow(keys, ks, a, b, t)
    t = EASES.get(B.get("ease", "smooth"), EASES["smooth"])(t)
    return {k: A.get(k, v) * (1 - t) + B.get(k, v) * t for k, v in REST.items()}

def flow(keys, ks, a, b, t):
    """Courbe d'Hermite : la vitesse reste continue d'une image clé à l'autre."""
    i = ks.index(a)
    prev, nxt = ks[max(i - 1, 0)], ks[min(i + 2, len(ks) - 1)]
    out = {}
    for k, d in REST.items():
        v0, v1, v2, v3 = (keys[str(j)].get(k, d) for j in (prev, a, b, nxt))
        m1 = (v2 - v0) / (b - prev) * (b - a)
        m2 = (v3 - v1) / (nxt - a) * (b - a)
        t2, t3 = t * t, t * t * t
        out[k] = ((2*t3 - 3*t2 + 1) * v1 + (t3 - 2*t2 + t) * m1
                  + (-2*t3 + 3*t2) * v2 + (t3 - t2) * m2)
        if k in ("scale", "sx", "sy"):
            out[k] = max(0.01, out[k])
    return out

def keyframe(p, name, frame, ease="flow", **values):
    if not 1 <= frame <= p["frames"]:
        raise ValueError("Image hors limites")
    if ease != "flow" and ease not in EASES:
        raise ValueError("ease : flow, linear, smooth, snap ou bounce")
    if any(values.get(k) is not None and values[k] <= 0 for k in ("scale", "sx", "sy")):
        raise ValueError("Les échelles doivent être positives")
    keys = part(p, name)["keys"]
    state = pose(keys, frame)
    state.update({k: v for k, v in values.items() if v is not None})
    state["ease"] = ease
    keys[str(frame)] = state

def matrix(p, name, frame):
    pt = p["parts"][name]
    s = pose(pt["keys"], frame)
    px, py = pt["pivot"]
    r = math.radians(s["rotation"])
    c, n = math.cos(r), math.sin(r)
    l = np.array([[c, -n], [n, c]]) @ np.diag([s["scale"] * s["sx"], s["scale"] * s["sy"]])
    m = np.eye(3)
    m[:2, :2] = l
    m[:2, 2] = np.array([px + s["x"], py + s["y"]]) - l @ [px, py]
    return matrix(p, pt["parent"], frame) @ m if pt["parent"] else m
