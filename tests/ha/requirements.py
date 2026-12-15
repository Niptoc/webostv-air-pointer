"""Print the requirements of the core integrations that this one depends on."""

import json
from pathlib import Path

import homeassistant.components

ROOT = Path(homeassistant.components.__path__[0])
todo, seen, requirements = ["frontend", "http", "websocket_api", "webostv"], set(), set()
while todo:
    if (domain := todo.pop()) in seen:
        continue
    seen.add(domain)
    manifest = json.loads((ROOT / domain / "manifest.json").read_text("utf-8"))
    requirements.update(manifest.get("requirements", []))
    todo += manifest.get("dependencies", []) + manifest.get("after_dependencies", [])
print("\n".join(sorted(requirements)))
