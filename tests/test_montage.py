import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import imageio.v2 as imageio
from PIL import Image, ImageDraw
from core.montage import montage
from core.assets import ASSETS

img = Image.new("RGB", (640, 360), "#3b6ea5")
ImageDraw.Draw(img).ellipse([220, 80, 420, 280], fill="#e0a070")
img.save(ASSETS / "_a.png")
base = dict(file="_a.png", duration=1, text="Après tout, voilà la réalité")
out = montage("_clip", [base], 320, 320)
Path(out).replace(ASSETS / "_b.mp4")
shots = [dict(base, transition=t) for t in ("flash", "blur", "shake")]
shots.append(dict(file="_b.mp4", duration=1.5, transition="fade"))
out = montage("_final", shots, 320, 320)
r = [f for f in imageio.get_reader(out)]
assert len(r) == 135
s = Image.new("RGB", (1280, 320))
for i, k in enumerate((2, 50, 85, 130)):
    s.paste(Image.fromarray(r[k]), (i * 320, 0))
s.save(Path(__file__).with_name("m.png"))
for n in ("_a.png", "_b.mp4"):
    (ASSETS / n).unlink()
print("OK")
