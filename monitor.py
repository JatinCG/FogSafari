"""Scheduled Lambda: re-check saved trips and email when the status changes.

When to check: every 30 minutes while train 1 is due within 4 hours (or just arrived),
otherwise every 3 hours. Finished trips are skipped. This keeps us inside the free
train-data quota while checking most often when it matters.

When to alert: immediately if things get worse (patchy data should not delay a warning),
but only after two checks in a row agree if things get better (one lucky reading should
not tell someone to relax)."""
import os
from datetime import datetime, timedelta, timezone

from lambda_function import CheckError, compute

MAX_TRIPS = 5
IST = timezone(timedelta(hours=5, minutes=30))
RANK = {"SAFE": 0, "RISKY": 1, "MISSED": 2}


def is_due(trip, now):
    arrive = trip.get("lastArrive")
    if not arrive:
        return True  # never checked
    hours_to = (datetime.fromisoformat(arrive) - now).total_seconds() / 3600
    if hours_to < -1:
        return False  # train 1 arrived over an hour ago: trip is over
    interval = 30 if hours_to <= 4 else 180
    return now.timestamp() - int(trip.get("lastChecked", 0)) >= interval * 60 - 60


def decide(last, pending, current):
    """Return (send_alert, new_last_status, new_pending_status)."""
    if not last:
        return current != "SAFE", current, ""
    if current == last:
        return False, last, ""
    if RANK[current] > RANK[last]:
        return True, current, ""
    if pending == current:
        return True, current, ""
    return False, last, current  # better, but wait for a second reading


def alert_text(trip, r):
    word = {"SAFE": "looks safe", "RISKY": "is at risk", "MISSED": "will probably be missed"}[r["status"]]
    notes = []
    if r["estimate"]:
        notes.append("These times are estimates.")
    if r.get("stale"):
        notes.append(f"The train data is {r['data_age_min']} minutes old.")
    if r.get("cushion"):
        notes.append(f"A platform is not known yet, so we added {r['cushion']} minutes of cushion.")
    return (f"FogSafar: your connection at {r['station']} {word}.\n"
            f"Train {trip['train1']} arrives {r['arrive'][11:16]} (platform {r['platform1'] or 'not known'}). "
            f"Train {trip['train2']} leaves {r['depart'][11:16]} (platform {r['platform2'] or 'not known'}).\n"
            f"Time to change: {r['spare_minutes']} minutes. {' '.join(notes)} Confirm at the station.")


def run(table, sns, topic_arn, now=None):
    now = now or datetime.now(IST)
    cutoff = (now.date() - timedelta(days=1)).isoformat()
    sent = 0
    for trip in table.scan()["Items"][:MAX_TRIPS]:
        if trip["date2"] < cutoff or not is_due(trip, now):
            continue
        try:
            r = compute(trip)
        except CheckError:
            continue
        alert, last, pending = decide(trip.get("lastStatus"), trip.get("pendingStatus"), r["status"])
        if alert:
            sns.publish(TopicArn=topic_arn, Subject=f"FogSafar: connection {r['status'].lower()}",
                        Message=alert_text(trip, r),
                        MessageAttributes={"email": {"DataType": "String", "StringValue": trip["email"]}})
            sent += 1
        table.update_item(Key={"tripId": trip["tripId"]},
                          UpdateExpression="SET lastStatus = :s, pendingStatus = :p, lastChecked = :c, lastArrive = :a",
                          ExpressionAttributeValues={":s": last, ":p": pending, ":c": int(now.timestamp()),
                                                     ":a": r["arrive"]})
    return sent


def handler(event=None, context=None):
    import boto3
    table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
    return {"alerts_sent": run(table, boto3.client("sns"), os.environ["TOPIC_ARN"])}
