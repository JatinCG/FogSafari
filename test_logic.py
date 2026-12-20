import unittest
from logic import check_connection


def leg1(arrival):
    return [{"stationCode": "NDLS", "isHalt": True,
             "scheduledArrival": "2026-12-18T10:05:00+05:30",
             "actualArrival": arrival}]


LEG2 = [{"stationCode": "NDLS", "isHalt": True,
         "scheduledDeparture": "2026-12-18T11:30:00+05:30"}]


class ConnectionTest(unittest.TestCase):
    def status(self, arrival):
        return check_connection(leg1(arrival), LEG2, "NDLS")["status"]

    def test_safe(self):
        self.assertEqual(self.status("2026-12-18T10:17:00+05:30"), "SAFE")

    def test_risky(self):
        self.assertEqual(self.status("2026-12-18T11:10:00+05:30"), "RISKY")

    def test_missed(self):
        self.assertEqual(self.status("2026-12-18T11:45:00+05:30"), "MISSED")

    def test_second_train_ends_here(self):
        ends = [{"stationCode": "NDLS", "isHalt": True,
                 "scheduledArrival": "2026-12-18T11:00:00+05:30"}]
        with self.assertRaisesRegex(ValueError, "ends its journey"):
            check_connection(leg1(None), ends, "NDLS")

    def test_unknown_platform_adds_cushion(self):
        known = [{"stationCode": "NDLS", "isHalt": True, "platform": "14",
                  "actualArrival": "2026-12-18T10:50:00+05:30"}]
        second = [{"stationCode": "NDLS", "isHalt": True, "platform": "2",
                   "scheduledDeparture": "2026-12-18T11:30:00+05:30"}]
        self.assertEqual(check_connection(known, second, "NDLS")["status"], "SAFE")   # 40 min, needs 35
        unknown = [{"stationCode": "NDLS", "isHalt": True,
                    "actualArrival": "2026-12-18T10:50:00+05:30"}]
        r = check_connection(unknown, second, "NDLS")                                # needs 45
        self.assertEqual((r["status"], r["cushion"]), ("RISKY", 10))

    def test_wrong_station(self):
        with self.assertRaises(ValueError):
            check_connection(leg1(None), LEG2, "CNB")


if __name__ == "__main__":
    unittest.main()
