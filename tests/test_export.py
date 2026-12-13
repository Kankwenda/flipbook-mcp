import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples"))
from demo import build
from core import export, assets

def test_gif():
    assert Path(export.export(build())).stat().st_size > 1000

def test_chemin_interdit():
    try:
        assets.load_image("../server.py")
        raise AssertionError("accès non bloqué")
    except ValueError:
        pass

if __name__ == "__main__":
    test_gif(); test_chemin_interdit(); print("OK")
