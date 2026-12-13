# Intégrer flipbook-mcp dans un APK Android

Le serveur tourne en ligne (mode HTTP), l'APK lui parle en JSON-RPC (MCP).

## Déployer le serveur (Render, gratuit)

1. Créer un compte sur render.com avec le compte GitHub (aucune carte demandée
   pour l'offre gratuite).
2. New → Blueprint → choisir le dépôt `flipbook-mcp`. Render lit `render.yaml`,
   construit le `Dockerfile` et génère le jeton `FLIPBOOK_TOKEN`.
3. L'adresse du serveur ressemble à `https://flipbook-mcp.onrender.com`.
   Le jeton se lit dans le tableau de bord Render (Environment).
4. Limites de l'offre gratuite : le serveur s'endort après ~15 min sans
   demande (le premier appel peut prendre ~1 min), et les fichiers
   (projets, exports) sont effacés à chaque redémarrage — l'APK doit
   télécharger l'animation juste après l'export.

Lancer en local pour tester : `FLIPBOOK_TOKEN=secret python server.py --http`
puis `http://127.0.0.1:8000/health` doit répondre `{"ok": true, ...}`.

## Appeler un outil depuis l'APK

`POST https://<serveur>/mcp` avec les en-têtes :

- `Content-Type: application/json`
- `Accept: application/json, text/event-stream`
- `Authorization: Bearer <FLIPBOOK_TOKEN>`

Corps JSON-RPC :

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
 "params": {"name": "create_project",
            "arguments": {"name": "demo", "frames": 24}}}
```

La réponse contient `result.content[0].text`. Pour `export_animation`,
ce texte est l'URL de téléchargement, par exemple `/exports/demo.gif` :
la télécharger avec le même en-tête `Authorization`.

### Kotlin (OkHttp)

```kotlin
val client = OkHttpClient()
fun callTool(name: String, args: JSONObject): String {
    val body = JSONObject()
        .put("jsonrpc", "2.0").put("id", 1).put("method", "tools/call")
        .put("params", JSONObject().put("name", name).put("arguments", args))
    val req = Request.Builder()
        .url("https://flipbook-mcp.onrender.com/mcp")
        .header("Accept", "application/json, text/event-stream")
        .header("Authorization", "Bearer VOTRE_JETON")
        .post(body.toString().toRequestBody("application/json".toMediaType()))
        .build()
    client.newCall(req).execute().use { resp ->
        val json = JSONObject(resp.body!!.string())
        return json.getJSONObject("result")
            .getJSONArray("content").getJSONObject(0).getString("text")
    }
}
// Exemple : créer, animer, exporter, puis télécharger le GIF
callTool("create_project", JSONObject().put("name", "demo").put("frames", 24))
callTool("add_character", JSONObject().put("project_name", "demo").put("prefix", "hero"))
callTool("animate_action", JSONObject().put("project_name", "demo")
    .put("prefix", "hero").put("action", "walk"))
val url = callTool("export_animation",
    JSONObject().put("project_name", "demo").put("fmt", "gif")) // /exports/demo.gif
```

### Flutter (package http)

```dart
Future<String> callTool(String name, Map<String, dynamic> args) async {
  final resp = await http.post(
    Uri.parse('https://flipbook-mcp.onrender.com/mcp'),
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json, text/event-stream',
      'Authorization': 'Bearer VOTRE_JETON',
    },
    body: jsonEncode({
      'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
      'params': {'name': name, 'arguments': args},
    }),
  );
  final json = jsonDecode(resp.body);
  return json['result']['content'][0]['text'] as String;
}
```

Ne jamais mettre le jeton dans le code public de l'APK si le serveur doit
rester privé : un APK peut être décompilé. Pour un usage personnel, c'est
acceptable ; pour publier l'APK, passer par un petit relais qui garde le jeton.
