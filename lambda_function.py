"""AWS Lambda entry points.
GET  /check?train1=&date1=&train2=&date2=&station=&transfer=   -> connection status
POST /trips  {train1,date1,train2,date2,station,transfer,email} -> save trip, subscribe email alerts"""
import json
import os
import uuid
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError

from logic import check_connection, find_stop
from railradar import get

HEADERS = {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"}
FIELDS = ("train1", "date1", "train2", "date2", "station")


class CheckError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def reply(code, body):
    return {"statusCode": code, "headers": HEADERS, "body": json.dumps(body)}


def data_age_minutes(*stamps):
    ages = []
    for stamp in stamps:
        try:
            ages.append(int((datetime.now(timezone.utc) - datetime.fromisoformat(stamp)).total_seconds() // 60))
        except (TypeError, ValueError):
            pass
    return max(ages) if ages else None


def compute(q):
    """Run one connection check. q holds the request fields. Raises CheckError."""
    missing = [k for k in FIELDS if not q.get(k)]
    if missing:
        raise CheckError(400, "Missing: " + ", ".join(missing))
    station = str(q["station"]).upper()
    try:
        transfer = int(q.get("transfer") or 20)
        first = get(f"/trains/{q['train1']}/live?date={q['date1']}")
        second = get(f"/trains/{q['train2']}/live?date={q['date2']}")
        result = check_connection(first["route"], second["route"], station, transfer)
    except ValueError as error:
        raise CheckError(400, str(error))
    except HTTPError as error:
        if error.code in (404, 422):
            raise CheckError(404, "Train or date not found. Check the number and that the train runs on "
                                  "the date it leaves its first station.")
        if error.code in (401, 403):
            raise CheckError(502, "The train data service rejected our access key.")
        if error.code == 429:
            raise CheckError(503, "The train data service limit has been reached. Try again later.")
        raise CheckError(502, f"The train data service returned an error ({error.code}).")
    except URLError:
        raise CheckError(502, "Train service is not reachable right now.")

    stop1 = find_stop(first["route"], station)
    result.update(station=station, delay1=stop1.get("delayArrival") or 0,
                  platform1=stop1.get("platform"),
                  platform2=find_stop(second["route"], station).get("platform"),
                  updated=first.get("lastUpdatedAt"))
    age = data_age_minutes(first.get("lastUpdatedAt"), second.get("lastUpdatedAt"))
    result.update(data_age_min=age, stale=age is not None and age > 60)
    return result


def lambda_handler(event, context=None):
    try:
        return reply(200, compute(event.get("queryStringParameters") or {}))
    except CheckError as error:
        return reply(error.code, {"error": str(error)})


def save_trip(event, table=None, sns=None):
    import boto3
    try:
        trip = json.loads(event.get("body") or "{}")
    except ValueError:
        return reply(400, {"error": "Request body must be JSON."})
    email = str(trip.get("email", "")).strip()
    if "@" not in email or "." not in email.split("@")[-1]:
        return reply(400, {"error": "Enter a valid email address."})
    try:
        compute(trip)  # reject trips that cannot be checked
    except CheckError as error:
        return reply(error.code, {"error": str(error)})

    table = table or boto3.resource("dynamodb").Table(os.environ["TABLE"])
    sns = sns or boto3.client("sns")
    item = {k: str(trip[k]) for k in FIELDS}
    item.update(tripId=uuid.uuid4().hex, email=email, transfer=int(trip.get("transfer") or 20))
    table.put_item(Item=item)
    sns.subscribe(TopicArn=os.environ["TOPIC_ARN"], Protocol="email", Endpoint=email,
                  Attributes={"FilterPolicy": json.dumps({"email": [email]})})
    return reply(200, {"saved": True, "message": "Saved. Open the confirmation email from AWS to start alerts."})


def handler(event, context=None):
    if event.get("routeKey") == "POST /trips":
        return save_trip(event)
    return lambda_handler(event, context)
