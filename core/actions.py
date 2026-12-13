import math
from .project import part
from .animate import keyframe
from . import presets

def action(p, n, name, start=1, end=None):
    """walk (toute la durée), run, jump, fall, wave."""
    end = end or p["frames"]
    if not 1 <= start < end <= p["frames"]:
        raise ValueError("Intervalle invalide")
    part(p, f"{n}_corps")
    def key(limb, f, **v):
        keyframe(p, f"{n}_{limb}", f, "flow", **v)
    if name == "walk":
        presets.walk(p, n)
    elif name == "jump":
        presets.jump(p, n, start, min(end, p["frames"] - 1))
    elif name == "run":
        for f in range(start, end + 1):
            u = (f - start) / 12 * 2 * math.pi
            key("corps", f, y=-9 * abs(math.sin(u)), rotation=12)
            for side, o in (("g", 0), ("d", math.pi)):
                key("cuisse_" + side, f, rotation=-45 * math.sin(u + o) - 12)
                key("tibia_" + side, f, rotation=45 + 40 * math.cos(u + o))
                key("bras_" + side, f, rotation=50 * math.sin(u + o))
                key("avantbras_" + side, f, rotation=-80)
    elif name == "fall":
        key("corps", start, rotation=0, y=0)
        key("corps", start + (end - start) // 3, rotation=-15, y=-5)
        keyframe(p, f"{n}_corps", end, "bounce", rotation=-90, y=62)
    elif name == "wave":
        key("bras_d", start, rotation=0)
        key("avantbras_d", start, rotation=0)
        for f in range(start + 6, end + 1, 6):
            key("bras_d", f, rotation=-120)
            key("avantbras_d", f, rotation=-60 if (f - start) % 12 else -10)
    else:
        raise ValueError("Action : walk, run, jump, fall ou wave")
