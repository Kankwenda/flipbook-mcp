import io
import os
import sys
from pathlib import Path
from fastmcp import FastMCP
from fastmcp.utilities.types import Image
from core import project, draw, rig, animate, export, presets, actions, montage, pixel

HTTP = "--http" in sys.argv or os.environ.get("FLIPBOOK_HTTP") == "1"
TOKEN = os.environ.get("FLIPBOOK_TOKEN", "")

mcp = FastMCP("flipbook", instructions="Créer, dessiner, articuler, animer, "
              "prévisualiser, exporter. Les calques suivent l'ordre de création.")

def _part(p, name):
    return p["parts"].setdefault(name, dict(shapes=[], image=None, parent=None,
                                            pivot=[0, 0], keys={}))

@mcp.tool
def create_project(name: str, width: int = 640, height: int = 360, fps: int = 24,
                   frames: int = 48, background: str = "white") -> str:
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
                 scale: float | None = None, sx: float | None = None,
                 sy: float | None = None, ease: str = "flow") -> str:
    """Pose une image clé. x/y : décalage depuis le dessin ; rotation en degrés."""
    p = project.load(project_name)
    animate.keyframe(p, part, frame, ease, x=x, y=y, rotation=rotation,
                     scale=scale, sx=sx, sy=sy)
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
    """Exporte en gif ou mp4 dans exports/. En mode HTTP, renvoie l'URL
    de téléchargement /exports/<fichier> au lieu du chemin local."""
    path = export.export(project.load(project_name), fmt)
    return f"/exports/{Path(path).name}" if HTTP else path

def _edit(name, action):
    p = project.load(name)
    result = action(p)
    project.save(p)
    return result or "OK"

@mcp.tool
def add_character(project_name: str, prefix: str, x: int = 100, y: int = 200,
                  color: str = "#1f2a44") -> str:
    """Bonhomme articulé avec coudes et genoux."""
    return _edit(project_name, lambda p: presets.character(p, prefix, x, y, color))

@mcp.tool
def walk_character(project_name: str, prefix: str, distance: int = 200, cycle: int = 16) -> str:
    """Marche sans glissement des pieds."""
    return _edit(project_name, lambda p: presets.walk(p, prefix, distance, cycle))

@mcp.tool
def jump_character(project_name: str, prefix: str, start: int = 1, end: int = 12,
                   height: int = 80) -> str:
    """Saut avec écrasement et étirement."""
    return _edit(project_name, lambda p: presets.jump(p, prefix, start, end, height))

@mcp.tool
def blink(project_name: str, eyes_part: str, every: int = 30) -> str:
    """Clignement d'une partie yeux (pivot au centre des yeux)."""
    return _edit(project_name, lambda p: presets.blink(p, eyes_part, every))

@mcp.tool
def show_expression(project_name: str, parts: list[str], choices: list[int]) -> str:
    """choices : indice de la partie visible pour chaque image."""
    return _edit(project_name, lambda p: presets.swap(p, parts, choices))

@mcp.tool
def talk_character(project_name: str, mouth_parts: list[str], start: int = 1,
                   end: int = 24) -> str:
    """Parole sans audio : 3 bouches fermée, mi-ouverte, ouverte."""
    return _edit(project_name, lambda p: presets.talk(p, mouth_parts, start, end))

@mcp.tool
def lipsync(project_name: str, mouth_parts: list[str], wav_file: str) -> str:
    """Bouches suivant le volume d'un WAV ; le son est ajouté au MP4."""
    return _edit(project_name, lambda p: presets.lipsync(p, mouth_parts, wav_file))

@mcp.tool
def make_mouths(filename: str, x: int, y: int, w: int) -> list[str]:
    """3 bouches depuis l'image. x, y : milieu des lèvres ; w : largeur."""
    return presets.mouths(filename, x, y, w)

@mcp.tool
def set_layer(project_name: str, part: str, frame: int = 1, z: int = 0,
              depth: float = 1) -> str:
    """z : devant/derrière à partir de frame. depth : parallaxe (0 = fixe)."""
    def act(p):
        pt = project.part(p, part)
        pt.setdefault("z", {})[str(frame)] = z
        pt["depth"] = depth
    return _edit(project_name, act)

@mcp.tool
def set_wave(project_name: str, part: str, amp: int = 6, length: int = 60,
             speed: float = 0.8) -> str:
    """Ondulation sous le pivot (cheveux, vêtements)."""
    if length <= 0 or not 0 <= amp <= 40:
        raise ValueError("length > 0, amp entre 0 et 40")
    return _edit(project_name, lambda p: project.part(p, part).update(
        wave=dict(amp=amp, length=length, speed=speed)))

@mcp.tool
def camera_key(project_name: str, frame: int, x: float = 0, y: float = 0,
               zoom: float = 1) -> str:
    """Travelling (x, y) et zoom."""
    if not 0.2 <= zoom <= 5:
        raise ValueError("zoom : 0.2 à 5")
    return _edit(project_name, lambda p: p.setdefault("camera", {}).update(
        {str(frame): dict(x=x, y=y, scale=zoom)}))

@mcp.tool
def camera_shake(project_name: str, start: int, end: int, amp: int = 8) -> str:
    """Tremblement de caméra."""
    return _edit(project_name, lambda p: p.setdefault("shakes", []).append(
        dict(start=start, end=end, amp=abs(amp))))

@mcp.tool
def add_effect(project_name: str, type: str, start: int, end: int, x: int = 320,
               y: int = 180) -> str:
    """type : speed_lines, flash, smoke ou impact."""
    if type not in ("speed_lines", "flash", "smoke", "impact"):
        raise ValueError("Effet inconnu")
    return _edit(project_name, lambda p: p.setdefault("effects", []).append(
        dict(type=type, start=start, end=end, x=x, y=y)))

@mcp.tool
def preview_sheet(project_name: str, count: int = 6) -> Image:
    """Planche de plusieurs images."""
    buf = io.BytesIO()
    presets.sheet(project.load(project_name), count).save(buf, "PNG")
    return Image(data=buf.getvalue(), format="png")

@mcp.tool
def make_eyelids(filename: str, eyes: list[list[int]]) -> list[str]:
    """Crée yeux ouverts, mi-clos et fermés depuis l'image."""
    return presets.eyelids(filename, eyes)

@mcp.tool
def blink_eyes(project_name: str, eye_parts: list[str], every: int = 60) -> str:
    """Clignement avec 3 parties : ouverts, mi-clos, fermés."""
    return _edit(project_name, lambda p: presets.blink_images(p, eye_parts, every))

@mcp.tool
def set_motion_blur(project_name: str, enabled: bool = True) -> str:
    """Active ou coupe le flou de mouvement à l'export."""
    return _edit(project_name, lambda p: p.update(blur=enabled))

@mcp.tool
def animate_action(project_name: str, prefix: str, action: str, start: int = 1,
                   end: int | None = None) -> str:
    """Personnage de add_character. action : walk, run, jump, fall, wave."""
    return _edit(project_name, lambda p: actions.action(p, prefix, action, start, end))

@mcp.tool
def set_pose(project_name: str, frame: int, poses: dict[str, dict]) -> str:
    """Pose plusieurs parties : {partie: {x, y, rotation, scale, sx, sy}}."""
    def act(p):
        for name, v in poses.items():
            if set(v) - set(animate.REST):
                raise ValueError("Clé de pose inconnue")
            animate.keyframe(p, name, frame, **v)
    return _edit(project_name, act)

@mcp.tool
def speak(project_name: str, mouths: dict[str, str], cues: list[tuple[int, str]]) -> str:
    """mouths : {closed|fv|a|o: partie}. cues : [[image, forme]] dans l'ordre."""
    return _edit(project_name, lambda p: presets.speak(p, mouths, cues))

@mcp.tool
def set_trail(project_name: str, part: str, length: int = 3) -> str:
    """Traînée derrière une partie (0 à 5)."""
    if not 0 <= length <= 5:
        raise ValueError("0 à 5")
    return _edit(project_name, lambda p: project.part(p, part).update(trail=length))

@mcp.tool
def preview_onion(project_name: str, frame: int, step: int = 3) -> Image:
    """Image avec pelure d'oignon (avant et après)."""
    img = presets.onion(project.load(project_name), frame, step)
    img.thumbnail((512, 512))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Image(data=buf.getvalue(), format="png")

@mcp.tool
def make_montage(name: str, shots: list[dict], width: int = 720, height: int = 720,
                 fps: int = 30, audio: str | None = None) -> str:
    """Monte images/clips de assets/ en MP4. Plan : {file, duration (s), text,
    glow, zoom: [début, fin], focus: [0-1, 0-1], from (s, clips),
    transition: cut|flash|fade|blur|shake, saturation}."""
    return montage.montage(name, shots, width, height, fps, audio)

@mcp.tool
def pixel_animation(name: str, frames: list[list[str]], palette: dict[str, str],
                    scale: int = 16, fps: int = 8) -> str:
    """GIF pixel art. Chaque image est une liste de lignes, 1 caractère = 1 pixel ;
    palette : {caractère: couleur} ; '.' = blanc."""
    return pixel.pixel_animation(name, frames, palette, scale, fps)

@mcp.tool
def set_pixel_style(project_name: str, size: int = 6) -> str:
    """Rend une scène en gros pixels (1 = désactivé, max 16)."""
    if not 1 <= size <= 16:
        raise ValueError("1 à 16")
    return _edit(project_name, lambda p: p.update(pixel=size))

# --- OAuth 2.1 minimal (pour ChatGPT) + jeton fixe (pour l'APK) ---
# ChatGPT ne sait pas envoyer un jeton fixe : il lui faut OAuth avec
# enregistrement dynamique du client et PKCE S256. Le mot de passe de
# connexion est FLIPBOOK_PASSWORD, ou FLIPBOOK_TOKEN à défaut.
# État en mémoire : un redémarrage du serveur demande une reconnexion.
import base64
import hashlib
import html
import secrets
import time
from urllib.parse import urlencode

BASE_URL = os.environ.get("FLIPBOOK_BASE_URL",
                          "https://flipbook-mcp.onrender.com").rstrip("/")
PASSWORD = os.environ.get("FLIPBOOK_PASSWORD", "") or TOKEN
_clients, _codes, _access, _refresh = {}, {}, {}, {}

def _bearer_ok(value):
    """Jeton fixe de l'APK ou jeton d'accès OAuth encore valide."""
    if not TOKEN:
        return True
    if value == f"Bearer {TOKEN}":
        return True
    tok = value[7:] if value.startswith("Bearer ") else ""
    return _access.get(tok, 0) > time.time()

@mcp.custom_route("/exports/{name}", methods=["GET"])
async def download(request):
    """Téléchargement d'une animation exportée (mode HTTP, pour l'APK)."""
    from starlette.responses import FileResponse, JSONResponse
    if not _bearer_ok(request.headers.get("authorization", "")) \
            and request.query_params.get("token") != TOKEN:
        return JSONResponse({"error": "jeton invalide"}, status_code=401)
    name = Path(request.path_params["name"]).name
    f = export.EXPORTS / name
    if not f.is_file():
        return JSONResponse({"error": "fichier introuvable"}, status_code=404)
    return FileResponse(f)

@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    from starlette.responses import JSONResponse
    return JSONResponse({"ok": True, "service": "flipbook-mcp"})

@mcp.custom_route("/.well-known/oauth-protected-resource", methods=["GET"])
async def oauth_resource(request):
    from starlette.responses import JSONResponse
    return JSONResponse({"resource": f"{BASE_URL}/mcp",
                         "authorization_servers": [BASE_URL],
                         "bearer_methods_supported": ["header"]})

@mcp.custom_route("/.well-known/oauth-authorization-server", methods=["GET"])
async def oauth_metadata(request):
    from starlette.responses import JSONResponse
    return JSONResponse({
        "issuer": BASE_URL,
        "authorization_endpoint": f"{BASE_URL}/oauth/authorize",
        "token_endpoint": f"{BASE_URL}/oauth/token",
        "registration_endpoint": f"{BASE_URL}/oauth/register",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "token_endpoint_auth_methods_supported": ["none"],
        "scopes_supported": ["flipbook"],
    })

@mcp.custom_route("/oauth/register", methods=["POST"])
async def oauth_register(request):
    """Enregistrement dynamique du client (ChatGPT)."""
    from starlette.responses import JSONResponse
    try:
        body = await request.json()
    except Exception:
        body = {}
    client_id = secrets.token_urlsafe(24)
    _clients[client_id] = {"redirect_uris": body.get("redirect_uris", []),
                           "name": body.get("client_name", "")}
    return JSONResponse({"client_id": client_id,
                         "redirect_uris": _clients[client_id]["redirect_uris"],
                         "grant_types": ["authorization_code", "refresh_token"],
                         "response_types": ["code"],
                         "token_endpoint_auth_method": "none"},
                        status_code=201)

def _login_form(params, error=""):
    hidden = "".join(
        f'<input type="hidden" name="{html.escape(k)}" '
        f'value="{html.escape(v)}">' for k, v in params.items())
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8">
<title>flipbook-mcp</title>
<body style="font-family:sans-serif;max-width:22em;margin:4em auto">
<h2>flipbook-mcp</h2>
<p>Entrez le mot de passe du serveur pour autoriser la connexion.</p>
{f'<p style="color:red">{html.escape(error)}</p>' if error else ''}
<form method="post" action="/oauth/authorize">{hidden}
<input type="password" name="password" autofocus
 style="width:100%;padding:.6em" placeholder="Mot de passe">
<button style="width:100%;padding:.6em;margin-top:.6em">Autoriser</button>
</form></body></html>"""

@mcp.custom_route("/oauth/authorize", methods=["GET", "POST"])
async def oauth_authorize(request):
    from starlette.responses import HTMLResponse, RedirectResponse
    if request.method == "GET":
        return HTMLResponse(_login_form(dict(request.query_params)))
    form = await request.form()
    params = {k: form[k] for k in
              ("client_id", "redirect_uri", "state", "code_challenge",
               "code_challenge_method", "scope", "response_type")
              if form.get(k)}
    if not PASSWORD or not secrets.compare_digest(
            str(form.get("password", "")), PASSWORD):
        return HTMLResponse(_login_form(params, "Mot de passe incorrect."),
                            status_code=401)
    client = _clients.get(params.get("client_id", ""))
    redirect = params.get("redirect_uri", "")
    if client is None or (client["redirect_uris"]
                          and redirect not in client["redirect_uris"]):
        return HTMLResponse("Client ou adresse de retour invalide.",
                            status_code=400)
    code = secrets.token_urlsafe(32)
    _codes[code] = {"client_id": params["client_id"], "redirect_uri": redirect,
                    "challenge": params.get("code_challenge", ""),
                    "exp": time.time() + 600}
    q = {"code": code}
    if params.get("state"):
        q["state"] = params["state"]
    return RedirectResponse(f"{redirect}?{urlencode(q)}", status_code=302)

def _issue_tokens():
    access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    _access[access] = time.time() + 3600
    _refresh[refresh] = time.time() + 30 * 86400
    return {"access_token": access, "token_type": "Bearer",
            "expires_in": 3600, "refresh_token": refresh, "scope": "flipbook"}

@mcp.custom_route("/oauth/token", methods=["POST"])
async def oauth_token(request):
    from starlette.responses import JSONResponse
    form = await request.form()
    grant = form.get("grant_type")
    if grant == "refresh_token":
        old = str(form.get("refresh_token", ""))
        if _refresh.pop(old, 0) > time.time():
            return JSONResponse(_issue_tokens())
        return JSONResponse({"error": "invalid_grant"}, status_code=400)
    if grant != "authorization_code":
        return JSONResponse({"error": "unsupported_grant_type"}, status_code=400)
    data = _codes.pop(str(form.get("code", "")), None)
    if not data or data["exp"] < time.time() \
            or form.get("client_id") != data["client_id"] \
            or form.get("redirect_uri") != data["redirect_uri"]:
        return JSONResponse({"error": "invalid_grant"}, status_code=400)
    if data["challenge"]:
        digest = hashlib.sha256(
            str(form.get("code_verifier", "")).encode()).digest()
        calc = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
        if not secrets.compare_digest(calc, data["challenge"]):
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
    return JSONResponse(_issue_tokens())

class _Auth:
    """Sur /mcp : jeton fixe de l'APK ou jeton OAuth de ChatGPT."""
    def __init__(self, app):
        self.app = app
    async def __call__(self, scope, receive, send):
        if TOKEN and scope["type"] == "http" and scope["path"].startswith("/mcp"):
            headers = dict(scope.get("headers", []))
            if not _bearer_ok(headers.get(b"authorization", b"").decode()):
                from starlette.responses import JSONResponse
                resp = JSONResponse({"error": "jeton invalide"}, status_code=401)
                resp.headers["WWW-Authenticate"] = (
                    f'Bearer resource_metadata="{BASE_URL}'
                    '/.well-known/oauth-protected-resource"')
                await resp(scope, receive, send)
                return
        await self.app(scope, receive, send)

if __name__ == "__main__":
    if HTTP:
        import uvicorn
        from starlette.middleware import Middleware
        app = mcp.http_app(stateless_http=True, json_response=True,
                           middleware=[Middleware(_Auth)])
        uvicorn.run(app, host="0.0.0.0",
                    port=int(os.environ.get("PORT", "8000")))
    else:
        mcp.run()
