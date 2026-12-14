import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image
from core.pixel import pixel_animation

top = ["..kkkk..", "..kssk..", "..ssss..", "...bb...", "..bbbb..", ".s.bb.s."]
a = top + ["..k..k..", ".kk..kk."]
b = top + ["...kk...", "..kkk..."]
f = pixel_animation("test_pixel", [a, b], {"k": "#222222", "s": "#f2c9a0", "b": "#2b5cff"})
im = Image.open(f)
assert im.n_frames == 2 and im.size == (128, 128)
print("OK")
