import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image
from core import project, presets, actions, export, draw, assets

Image.new("RGBA", (4, 4), (255, 0, 0, 128)).save(assets.ASSETS / "_a.png")
part = dict(shapes=[], image=dict(file="_a.png", x=0, y=0, width=None))
assert draw.sprite(part, (8, 8)).getpixel((1, 1))[3] == 128
(assets.ASSETS / "_a.png").unlink()
p = project.create("test_v4", frames=36)
for i, name in enumerate(("run", "fall", "wave")):
    presets.character(p, name, 100 + 200 * i, 220)
    actions.action(p, name, name)
p["parts"]["run_bras_d"]["trail"] = 3
project.save(p)
presets.sheet(p, 6).save(Path(__file__).with_name("v4_sheet.png"))
presets.onion(p, 12)
for fmt in ("gif", "mp4"):
    print(export.export(p, fmt))
print("OK")
