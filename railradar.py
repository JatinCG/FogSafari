"""Small RailRadar client. Saves responses to save the monthly quota."""
import json
import os
import time
from pathlib import Path
from urllib.request import Request, urlopen

CACHE = Path(os.environ.get("CACHE_DIR", "cache"))


def get(path, max_age=600):
    CACHE.mkdir(exist_ok=True)
    saved = CACHE / (path.strip("/").replace("/", "_").replace("?", "_") + ".json")
    if saved.exists() and time.time() - saved.stat().st_mtime < max_age:
        return json.loads(saved.read_text(encoding="utf-8"))

    request = Request("https://api.railradar.in/v1" + path,
                      headers={"Authorization": f"Bearer {os.environ['RAIL_KEY']}",
                               "User-Agent": "fogsafar"})
    with urlopen(request, timeout=15) as response:
        data = json.load(response)["data"]
    saved.write_text(json.dumps(data), encoding="utf-8")
    return data
