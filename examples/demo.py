import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import project, draw, rig, animate, export

def build():
    d = json.loads(Path(__file__).with_name("ninja.json").read_text())
    p = project.create(d["name"], background=d["background"])
    for name, src in d["parts"].items():
        p["parts"][name] = dict(shapes=[], image=None, parent=None, pivot=[0, 0], keys={})
        for s in src["shapes"]:
            draw.add_shape(p["parts"][name], s)
        rig.attach(p, name, src.get("parent"), src.get("pivot"))
        for f, (x, y, r) in src.get("keys", {}).items():
            animate.keyframe(p, name, int(f), x=x, y=y, rotation=r)
    project.save(p)
    return p

if __name__ == "__main__":
    print(export.export(build(), sys.argv[1] if len(sys.argv) > 1 else "gif"))
