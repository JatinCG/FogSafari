"""Usage: python find_trains.py FROM TO [AFTER]
Example: python find_trains.py NDLS LKO 10:30
Lists trains that leave FROM at or after AFTER (24-hour time), earliest first."""
import sys

from railradar import get

if len(sys.argv) not in (3, 4):
    sys.exit(__doc__)
after = sys.argv[3] if len(sys.argv) == 4 else "00:00"
data = get(f"/trains/between/{sys.argv[1].upper()}/{sys.argv[2].upper()}", max_age=86400)

rows = [t for t in data["trains"] if t["from"].get("departure", "") >= after]
rows.sort(key=lambda t: t["from"]["departure"])
print(f"{len(rows)} trains leave {data['from']['name']} for {data['to']['name']} after {after}\n")
print(f"{'Train':6} {'Leaves':6} {'Arrives':7} Days                         Name")
for t in rows:
    days = ",".join(d[:3] for d in t["train"]["runDays"]) if len(t["train"]["runDays"]) < 7 else "daily"
    print(f"{t['train']['number']:6} {t['from']['departure']:6} {t['to'].get('arrival', '?'):7} "
          f"{days:28} {t['train']['name']}")
