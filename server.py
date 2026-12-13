import io
from fastmcp import FastMCP
from fastmcp.utilities.types import Image
from core import project, draw, rig, animate, export
from core import presets

mcp = FastMCP("flipbook", instructions="Créer, dessiner, articuler, animer, "
              "prévisualiser, exporter. Les calques suivent l'ordre de création.")

def _part(p, name):
    return p["parts"].setdefault(name, dict(shapes=[], image=None, parent=None,
                                            pivot=[0, 0], keys={}))

@mcp.tool
def create_project(name: str, width: int = 640, height: int = 360, fps: int = 12,
                   frames: int = 24, background: str = "white") -> str:
    """Crée (ou remplace) un projet. background : couleur ou image de assets/."""
    project.create(name, width, height, fps, frames, background)
    return "Projet créé"

@mcp.tool
def draw_shapes(project_name: str, part: str, shapes: list[dict]) -> str:
    """Dessine sur une partie. Forme : {type: line|rect|ellipse|polygon|text,
    points: [[x,y],...], color, fill, width, text, size}. rect/ellipse : 2 coins."""
    p = project.load(project_name)
    for s in shapes:
        draw.add_shape(_part(p, part), s)
    draw.sprite(p["parts"][part], (p["width"], p["height"]))  # valide les formes
    project.save(p)
    return "Dessiné"

@mcp.tool
def import_image(project_name: str, part: str, filename: str, x: int = 0,
                 y: int = 0, width: int | None = None) -> str:
    """Place une image du dossier assets/ sur une partie."""
    if width is not None and not 1 <= width <= 1280:
        raise ValueError("width : 1 à 1280")
    p = project.load(project_name)
    _part(p, part)["image"] = dict(file=filename, x=x, y=y, width=width)
    draw.sprite(p["parts"][part], (p["width"], p["height"]))
    project.save(p)
    return "Image importée"

@mcp.tool
def rig_part(project_name: str, part: str, parent: str | None = None,
             pivot: list[int] | None = None) -> str:
    """Attache une partie à un parent et fixe son articulation [x,y]."""
    p = project.load(project_name)
    rig.attach(p, part, parent, pivot)
    project.save(p)
    return "Articulation définie"

@mcp.tool
def animate_part(project_name: str, part: str, frame: int, x: float | None = None,
                 y: float | None = None, rotation: float | None = None,
                 scale: float | None = None) -> str:
    """Pose une image clé. x/y : décalage depuis le dessin ; rotation en degrés."""
    p = project.load(project_name)
    animate.keyframe(p, part, frame, x=x, y=y, rotation=rotation, scale=scale)
    project.save(p)
    return "Image clé ajoutée"

@mcp.tool
def get_scene(project_name: str) -> dict:
    """Retourne le contenu du projet."""
    return project.load(project_name)

@mcp.tool
def delete_part(project_name: str, part: str) -> str:
    """Supprime une partie (ses enfants sont détachés)."""
    p = project.load(project_name)
    project.part(p, part)
    del p["parts"][part]
    for other in p["parts"].values():
        if other["parent"] == part:
            other["parent"] = None
    project.save(p)
    return "Supprimée"

@mcp.tool
def preview_frame(project_name: str, frame: int = 1) -> Image:
    """Aperçu réduit (512 px max) d'une image."""
    img = export.render(project.load(project_name), frame)
    img.thumbnail((512, 512))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Image(data=buf.getvalue(), format="png")

@mcp.tool
def export_animation(project_name: str, fmt: str = "gif") -> str:
    """Exporte en gif ou mp4 dans exports/."""
    return export.export(project.load(project_name), fmt)

if __name__ == "__main__":
    mcp.run()
