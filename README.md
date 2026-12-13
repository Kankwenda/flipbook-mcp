# flipbook-mcp
Serveur MCP d'animation image par image, sans génération d'images par IA.

```
pip install -r requirements.txt
python examples/demo.py gif
python tests/test_export.py
```
Configuration d'un client MCP local :
```json
{"mcpServers": {"flipbook": {"command": "python", "args": ["/chemin/flipbook-mcp/server.py"]}}}
```
Images à importer : dossier `assets/`. Résultats : dossier `exports/`.
Version locale uniquement (pas encore d'hébergement en ligne ni de comptes).
