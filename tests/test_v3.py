import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw
from core import project, presets, export, animate, assets

img = Image.new("RGB", (200, 200), (210, 165, 130))
ImageDraw.Draw(img).ellipse([80, 90, 120, 110], fill="white")
img.save(assets.ASSETS / "_visage.png")
assert len(presets.eyelids("_visage.png", [[100, 100, 44, 24]])) == 3
keys = {"1": dict(x=0), "10": dict(x=50, ease="flow"), "20": dict(x=100, ease="flow")}
assert abs(animate.pose(keys, 10)["x"] - 50) < 1e-6
p = project.create("test_v3", frames=36)
presets.character(p, "a", 80, 240)
presets.walk(p, "a", 250)
print(export.export(p, "mp4"))
for f in ("_visage.png", "yeux_0.png", "yeux_1.png", "yeux_2.png"):
    (assets.ASSETS / f).unlink()
print("OK")
