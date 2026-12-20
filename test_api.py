import unittest
from urllib.error import HTTPError

import lambda_function as lf


def failing(code):
    def fake_get(path):
        raise HTTPError("url", code, "msg", {}, None)
    return fake_get


QUERY = {"queryStringParameters": dict(train1="1", date1="d", train2="2", date2="d", station="NDLS")}


class ApiErrorTest(unittest.TestCase):
    def run_with(self, code):
        lf.get = failing(code)
        r = lf.lambda_handler(QUERY)
        return r["statusCode"], r["body"]

    def test_not_running_is_404(self):
        code, body = self.run_with(422)
        self.assertEqual(code, 404)
        self.assertIn("runs on", body)

    def test_bad_key_says_so(self):
        code, body = self.run_with(401)
        self.assertEqual(code, 502)
        self.assertIn("access key", body)

    def test_quota_says_so(self):
        self.assertEqual(self.run_with(429)[0], 503)


if __name__ == "__main__":
    unittest.main()
