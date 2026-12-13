from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .assets import load_image

_FONT = Path(__file__).resolve().parent.parent / "fonts" / "DejaVuSans-Bold.ttf"

def _font(size):
    for path in (str(_FONT),
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "arial.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return None  # police par défaut de Pillow (sans accents)

def add_shape(part, shape):
    if shape.get("type") not in ("line", "rect", "ellipse", "polygon", "text"):
        raise ValueError("type : line, rect, ellipse, polygon ou text")
    if len(part["shapes"]) >= 200:
        raise ValueError("200 formes maximum par partie")
    part["shapes"].append(shape)

def sprite(part, size):
    img = Image.new("RGBA", size)
    if part.get("image"):
        i = part["image"]
        src = load_image(i["file"])
        if i.get("width"):
            src = src.resize((i["width"], max(1, round(src.height * i["width"] / src.width))))
        img.paste(src, (i["x"], i["y"]))
    big = Image.new("RGBA", (size[0] * 2, size[1] * 2))
    d = ImageDraw.Draw(big)
    for s in part["shapes"]:
        kind, pts = s["type"], [(q[0] * 2, q[1] * 2) for q in s["points"]]
        fill, line, w = s.get("fill"), s.get("color", "black"), s.get("width", 3) * 2
        if kind == "line":
            d.line(pts, fill=line, width=w, joint="curve")
        elif kind == "rect":
            d.rectangle(pts, fill=fill, outline=line, width=w)
        elif kind == "ellipse":
            d.ellipse(pts, fill=fill, outline=line, width=w)
        elif kind == "polygon":
            d.polygon(pts, fill=fill, outline=line, width=w)
        else:
            d.text(pts[0], s["text"], fill=line, font=_font(s.get("size", 24) * 2))
    img.alpha_composite(big.resize(size, Image.Resampling.LANCZOS))
    return img
