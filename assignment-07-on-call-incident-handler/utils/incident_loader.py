import json
from pathlib import Path
from typing import Any


def load_incident_json(path: str) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)
