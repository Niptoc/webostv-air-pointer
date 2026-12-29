"""Print the requirements of this integration and of the core ones it depends on."""

import json
import re
from pathlib import Path

import homeassistant.components

ROOT = Path(homeassistant.components.__path__[0])
OWN = Path(__file__).parents[2] / "custom_components/webostv_air_pointer/manifest.json"
own = json.loads(OWN.read_text("utf-8"))
todo, seen, requirements = own["dependencies"], set(), set()
while todo:
    if (domain := todo.pop()) in seen:
        continue
    seen.add(domain)
    manifest = json.loads((ROOT / domain / "manifest.json").read_text("utf-8"))
    requirements.update(manifest.get("requirements", []))
    todo += manifest.get("dependencies", []) + manifest.get("after_dependencies", [])
# The test harness can pin an older core: this integration's own requirements win
names = {re.split("[<>=~!]", requirement)[0] for requirement in own["requirements"]}
requirements = {r for r in requirements if re.split("[<>=~!]", r)[0] not in names}
print("\n".join(sorted(requirements | set(own["requirements"]))))
