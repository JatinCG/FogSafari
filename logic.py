from datetime import datetime


def find_stop(route, station):
    """Return the halt at this station, or None."""
    for stop in route:
        if stop["stationCode"] == station and stop.get("isHalt"):
            return stop
    return None


def check_connection(route1, route2, station, transfer_min=20):
    first = find_stop(route1, station)
    second = find_stop(route2, station)
    if not first or not second:
        raise ValueError(f"Both trains must stop at {station}")

    arrive = first.get("actualArrival") or first.get("scheduledArrival")
    depart = second.get("actualDeparture") or second.get("scheduledDeparture")
    if not arrive:
        raise ValueError(f"Train 1 starts at {station}, so it has no arrival there. "
                         "Pick a first train that arrives at this station.")
    if not depart:
        raise ValueError(f"Train 2 ends its journey at {station}, so nothing leaves from there. "
                         "Pick a second train that departs from this station.")

    spare = int((datetime.fromisoformat(depart)
                 - datetime.fromisoformat(arrive)).total_seconds() // 60)

    if spare < 0:
        status = "MISSED"
    elif spare < transfer_min + 15:
        status = "RISKY"
    else:
        status = "SAFE"

    confirmed = (first.get("provenance") == "observed"
                 and second.get("provenance") == "observed")
    return {"status": status, "spare_minutes": spare,
            "arrive": arrive, "depart": depart, "estimate": not confirmed}
