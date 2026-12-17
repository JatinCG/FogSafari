import json, os
from datetime import date, timedelta
from urllib.request import Request, urlopen
from urllib.error import HTTPError

key = os.environ["RAIL_KEY"]

for days_ago in (2, 3, 4):
    day = (date.today() - timedelta(days=days_ago)).isoformat()
    req = Request(f"https://api.railradar.in/v1/trains/12301/live?date={day}",
                  headers={"Authorization": f"Bearer {key}", "User-Agent": "fogsafar"})
    try:
        with urlopen(req, timeout=15) as r:
            data = json.load(r)["data"]
    except HTTPError as e:
        print(day, "error", e.code)
        continue
    print(day)
    for stop in data["route"]:
        if "NDLS" in json.dumps(stop):
            print(json.dumps(stop, indent=2))