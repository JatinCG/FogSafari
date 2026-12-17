import json, os
from urllib.request import Request, urlopen

key = os.environ["RAIL_KEY"]
req = Request("https://api.railradar.in/v1/trains/12301/live",
              headers={"Authorization": f"Bearer {key}", "User-Agent": "fogsafar"})

with urlopen(req, timeout=15) as r:
    print(json.dumps(json.load(r), indent=2))