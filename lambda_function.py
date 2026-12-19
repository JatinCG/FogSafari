"""AWS Lambda entry point: GET /check?train1=&date1=&train2=&date2=&station=&transfer="""
import json
from urllib.error import HTTPError, URLError

from logic import check_connection, find_stop
from railradar import get

HEADERS = {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"}


def reply(code, body):
    return {"statusCode": code, "headers": HEADERS, "body": json.dumps(body)}


def lambda_handler(event, context=None):
    q = event.get("queryStringParameters") or {}
    missing = [k for k in ("train1", "date1", "train2", "date2", "station") if not q.get(k)]
    if missing:
        return reply(400, {"error": "Missing: " + ", ".join(missing)})
    station = q["station"].upper()
    try:
        transfer = int(q.get("transfer", 20))
        first = get(f"/trains/{q['train1']}/live?date={q['date1']}")
        second = get(f"/trains/{q['train2']}/live?date={q['date2']}")
        result = check_connection(first["route"], second["route"], station, transfer)
    except ValueError as error:
        return reply(400, {"error": str(error)})
    except HTTPError as error:
        msg = "Train or date not found. Check the number and the date it leaves its first station."
        return reply(404 if error.code in (404, 422) else 502, {"error": msg})
    except URLError:
        return reply(502, {"error": "Train service is not reachable right now."})

    result["station"] = station
    result["delay1"] = find_stop(first["route"], station).get("delayArrival") or 0
    result["platform1"] = find_stop(first["route"], station).get("platform")
    result["platform2"] = find_stop(second["route"], station).get("platform")
    result["updated"] = first.get("lastUpdatedAt")
    return reply(200, result)
