import math
from .project import part

REST = dict(x=0, y=0, rotation=0, scale=1)

def keyframe(p, name, frame, **values):
    if not 1 <= frame <= p["frames"]:
        raise ValueError("Image hors limites")
    if values.get("scale") is not None and values["scale"] <= 0:
        raise ValueError("scale doit être positif")
    keys = part(p, name)["keys"]
    state = pose(keys, frame)
    state.update({k: v for k, v in values.items() if v is not None})
    keys[str(frame)] = state

def pose(keys, frame):
    if not keys:
        return dict(REST)
    ks = sorted(map(int, keys))
    a = max((k for k in ks if k <= frame), default=ks[0])
    b = min((k for k in ks if k >= frame), default=ks[-1])
    t = 0 if a == b else (frame - a) / (b - a)
    t = t * t * (3 - 2 * t)  # départ et arrivée en douceur
    return {k: keys[str(a)][k] * (1 - t) + keys[str(b)][k] * t for k in REST}

def matrix(p, name, frame):
    """Transformation 3x3 d'une partie, parents compris (rotation horaire)."""
    import numpy as np
    pt = p["parts"][name]
    s = pose(pt["keys"], frame)
    px, py = pt["pivot"]
    r = math.radians(s["rotation"])
    c, n = math.cos(r) * s["scale"], math.sin(r) * s["scale"]
    m = np.array([[c, -n, px + s["x"] - c * px + n * py],
                  [n, c, py + s["y"] - n * px - c * py],
                  [0, 0, 1]])
    return matrix(p, pt["parent"], frame) @ m if pt["parent"] else m
