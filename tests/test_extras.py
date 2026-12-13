import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import project, presets, export

p = project.create("test_extras", background="#88aacc", frames=36)
presets.character(p, "a", 80, 240)
presets.walk(p, "a", 300)
p["effects"] = [dict(type="smoke", start=4, end=12, x=80, y=300),
                dict(type="impact", start=26, end=32, x=480, y=150)]
p["camera"] = {"1": dict(x=0, y=0, scale=1), "36": dict(x=40, y=20, scale=1.2)}
p["parts"]["a_corps"]["wave"] = dict(amp=3, length=60, speed=1)
project.save(p)
presets.sheet(p, 9).save(Path(__file__).with_name("walk_sheet.png"))
print(export.export(p, "mp4"))
