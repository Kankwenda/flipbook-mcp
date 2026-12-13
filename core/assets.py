from PIL import Image
from .project import ROOT

ASSETS = ROOT / "assets"
MAX_BYTES, MAX_SIDE = 5_000_000, 4096

def load_image(filename):
    f = (ASSETS / filename).resolve()
    if not f.is_relative_to(ASSETS.resolve()) or not f.is_file():
        raise ValueError("Image introuvable dans assets/")
    if f.stat().st_size > MAX_BYTES:
        raise ValueError("Image trop lourde (5 Mo max)")
    with Image.open(f) as im:
        if max(im.size) > MAX_SIDE:
            raise ValueError("Image trop grande (4096 px max)")
        return im.convert("RGBA")
