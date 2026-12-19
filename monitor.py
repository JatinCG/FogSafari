"""Scheduled Lambda: re-check saved trips and email when the status changes."""
import os
from datetime import datetime, timedelta, timezone

from lambda_function import CheckError, compute

MAX_TRIPS = 5  # keeps us inside the free train-data quota
IST = timezone(timedelta(hours=5, minutes=30))


def alert_text(trip, r):
    word = {"SAFE": "looks safe", "RISKY": "is at risk", "MISSED": "will probably be missed"}[r["status"]]
    return (f"FogSafar: your connection at {r['station']} {word}.\n"
            f"Train {trip['train1']} arrives {r['arrive'][11:16]} (platform {r['platform1'] or 'not known'}). "
            f"Train {trip['train2']} leaves {r['depart'][11:16]} (platform {r['platform2'] or 'not known'}).\n"
            f"Time to change: {r['spare_minutes']} minutes. "
            f"{'These times are estimates. ' if r['estimate'] else ''}Confirm at the station.")


def should_alert(previous, current):
    return current != previous and (current != "SAFE" or previous is not None)


def run(table, sns, topic_arn, today=None):
    cutoff = ((today or datetime.now(IST).date()) - timedelta(days=1)).isoformat()
    sent = 0
    for trip in table.scan()["Items"][:MAX_TRIPS]:
        if trip["date2"] < cutoff:
            continue
        try:
            r = compute(trip)
        except CheckError:
            continue
        if should_alert(trip.get("lastStatus"), r["status"]):
            sns.publish(TopicArn=topic_arn, Subject=f"FogSafar: connection {r['status'].lower()}",
                        Message=alert_text(trip, r),
                        MessageAttributes={"email": {"DataType": "String", "StringValue": trip["email"]}})
            sent += 1
        table.update_item(Key={"tripId": trip["tripId"]},
                          UpdateExpression="SET lastStatus = :s",
                          ExpressionAttributeValues={":s": r["status"]})
    return sent


def handler(event=None, context=None):
    import boto3
    table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
    return {"alerts_sent": run(table, boto3.client("sns"), os.environ["TOPIC_ARN"])}
