import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"

def path(name):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name):
        raise ValueError("Nom invalide : lettres, chiffres, - et _ seulement")
    return PROJECTS / f"{name}.json"

def create(name, width=640, height=360, fps=24, frames=48, background="white"):
    if not (16 <= width <= 1280 and 16 <= height <= 1280 and 1 <= fps <= 30 and 1 <= frames <= 240):
        raise ValueError("Limites : 16-1280 px, 1-30 fps, 1-240 images")
    p = dict(name=name, width=width, height=height, fps=fps, frames=frames,
             background=background, parts={})
    save(p)
    return p

def load(name):
    return json.loads(path(name).read_text())

def save(p):
    PROJECTS.mkdir(exist_ok=True)
    if len(p["parts"]) > 100:
        raise ValueError("100 parties maximum")
    tmp = path(p["name"]).with_suffix(".tmp")
    tmp.write_text(json.dumps(p, allow_nan=False))
    tmp.replace(path(p["name"]))

def part(p, name):
    if name not in p["parts"]:
        raise ValueError(f"Partie inconnue : {name}")
    return p["parts"][name]
