import unittest
from datetime import datetime, timedelta, timezone

import monitor

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 20, 12, 0, tzinfo=IST)


class FakeTable:
    def __init__(self, items):
        self.items, self.updates = items, {}

    def scan(self):
        return {"Items": self.items}

    def update_item(self, Key, ExpressionAttributeValues, **_):
        self.updates[Key["tripId"]] = ExpressionAttributeValues


class FakeSns:
    def __init__(self):
        self.sent = []

    def publish(self, **kw):
        self.sent.append(kw)


def result(status):
    return {"status": status, "station": "NDLS", "arrive": "2026-12-20T14:00:00+05:30",
            "depart": "2026-12-20T15:00:00+05:30", "platform1": "14", "platform2": "2",
            "spare_minutes": 32, "estimate": True, "stale": False, "cushion": 0}


class MonitorTest(unittest.TestCase):
    def go(self, current, **trip_fields):
        trip = {"tripId": "t1", "email": "a@b.in", "train1": "1", "train2": "2", "date2": "2026-12-20"}
        trip.update(trip_fields)
        table, sns = FakeTable([trip]), FakeSns()
        monitor.compute = lambda t: result(current)
        sent = monitor.run(table, sns, "arn", now=NOW)
        return sent, table.updates.get("t1"), sns

    def test_first_safe_is_quiet(self):
        sent, saved, _ = self.go("SAFE")
        self.assertEqual((sent, saved[":s"]), (0, "SAFE"))

    def test_first_risky_alerts(self):
        self.assertEqual(self.go("RISKY")[0], 1)

    def test_worse_alerts_immediately_to_right_person(self):
        sent, _, sns = self.go("RISKY", lastStatus="SAFE", lastArrive="2026-12-20T14:00:00+05:30",
                               lastChecked=int(NOW.timestamp()) - 3600)
        self.assertEqual(sent, 1)
        self.assertEqual(sns.sent[0]["MessageAttributes"]["email"]["StringValue"], "a@b.in")

    def test_improvement_needs_two_readings(self):
        base = dict(lastStatus="MISSED", lastArrive="2026-12-20T14:00:00+05:30",
                    lastChecked=int(NOW.timestamp()) - 3600)
        sent, saved, _ = self.go("RISKY", **base)
        self.assertEqual((sent, saved[":s"], saved[":p"]), (0, "MISSED", "RISKY"))
        sent, saved, _ = self.go("RISKY", pendingStatus="RISKY", **base)
        self.assertEqual((sent, saved[":s"]), (1, "RISKY"))

    def test_same_status_no_repeat(self):
        self.assertEqual(self.go("RISKY", lastStatus="RISKY", lastArrive="2026-12-20T14:00:00+05:30",
                                 lastChecked=int(NOW.timestamp()) - 3600)[0], 0)

    def test_far_trip_checked_only_every_3_hours(self):
        far = "2026-12-20T22:00:00+05:30"
        self.assertIsNone(self.go("RISKY", lastStatus="SAFE", lastArrive=far,
                                  lastChecked=int(NOW.timestamp()) - 3600)[1])
        self.assertIsNotNone(self.go("RISKY", lastStatus="SAFE", lastArrive=far,
                                     lastChecked=int(NOW.timestamp()) - 3 * 3600)[1])

    def test_near_trip_checked_every_30_minutes(self):
        near = "2026-12-20T14:00:00+05:30"
        self.assertIsNone(self.go("RISKY", lastStatus="SAFE", lastArrive=near,
                                  lastChecked=int(NOW.timestamp()) - 600)[1])
        self.assertIsNotNone(self.go("RISKY", lastStatus="SAFE", lastArrive=near,
                                     lastChecked=int(NOW.timestamp()) - 31 * 60)[1])

    def test_finished_and_old_trips_skipped(self):
        self.assertIsNone(self.go("MISSED", lastStatus="SAFE", lastArrive="2026-12-20T09:00:00+05:30",
                                  lastChecked=0)[1])
        self.assertIsNone(self.go("MISSED", date2="2026-12-10")[1])


if __name__ == "__main__":
    unittest.main()
