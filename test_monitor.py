import unittest
from datetime import date

import monitor


class FakeTable:
    def __init__(self, items):
        self.items, self.updates = items, {}

    def scan(self):
        return {"Items": self.items}

    def update_item(self, Key, ExpressionAttributeValues, **_):
        self.updates[Key["tripId"]] = ExpressionAttributeValues[":s"]


class FakeSns:
    def __init__(self):
        self.sent = []

    def publish(self, **kw):
        self.sent.append(kw)


def result(status):
    return {"status": status, "station": "NDLS", "arrive": "2026-12-20T10:28:00+05:30",
            "depart": "2026-12-20T11:00:00+05:30", "platform1": "14", "platform2": "2",
            "spare_minutes": 32, "estimate": True}


class MonitorTest(unittest.TestCase):
    def run_once(self, previous, current, date2="2026-12-20"):
        trip = {"tripId": "t1", "email": "a@b.in", "train1": "1", "train2": "2", "date2": date2}
        if previous:
            trip["lastStatus"] = previous
        table, sns = FakeTable([trip]), FakeSns()
        monitor.compute = lambda t: result(current)
        sent = monitor.run(table, sns, "arn", today=date(2026, 12, 20))
        return sent, table, sns

    def test_first_safe_is_quiet(self):
        sent, table, _ = self.run_once(None, "SAFE")
        self.assertEqual(sent, 0)
        self.assertEqual(table.updates["t1"], "SAFE")

    def test_worse_sends_one_alert_to_right_person(self):
        sent, _, sns = self.run_once("SAFE", "RISKY")
        self.assertEqual(sent, 1)
        self.assertEqual(sns.sent[0]["MessageAttributes"]["email"]["StringValue"], "a@b.in")

    def test_same_status_no_repeat(self):
        self.assertEqual(self.run_once("RISKY", "RISKY")[0], 0)

    def test_recovery_alerts(self):
        self.assertEqual(self.run_once("MISSED", "SAFE")[0], 1)

    def test_old_trip_skipped(self):
        self.assertEqual(self.run_once("SAFE", "MISSED", date2="2026-12-10")[0], 0)


if __name__ == "__main__":
    unittest.main()
