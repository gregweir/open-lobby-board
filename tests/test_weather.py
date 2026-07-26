import unittest, os, tempfile, shutil
from lib import weather as W

SAMPLE = {
    "current": {"temperature_2m": 18.4, "weather_code": 2, "apparent_temperature": 17.0},
    "daily": {
        "time": ["2026-07-25", "2026-07-26", "2026-07-27", "2026-07-28"],
        "temperature_2m_max": [22, 24, 21, 19],
        "temperature_2m_min": [14, 15, 13, 12],
        "weather_code": [2, 3, 61, 80],
    },
}

class TestWeather(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def tearDown(self):
        shutil.rmtree(self.d)

    def test_parse_basic(self):
        w = W.parse_weather(SAMPLE)
        self.assertEqual(w["temp"], 18.4)
        self.assertEqual(w["code"], 2)
        self.assertEqual(w["condition"], "Partly cloudy")
        self.assertEqual(w["high"], 22)
        self.assertEqual(w["low"], 14)
        self.assertEqual(len(w["forecast"]), 3)
        self.assertEqual(w["forecast"][0]["high"], 24)
        self.assertTrue(w["summary"] and w["condition"],
                         "summary and condition should be non-empty strings")

    def test_wmo_known_codes(self):
        self.assertEqual(W.WMO_CODE[0]["label"], "Clear sky")
        self.assertEqual(W.WMO_CODE[61]["label"], "Slight rain")

    def test_fetch_uses_cache_and_opener(self):
        calls = {"n": 0}
        def opener(url):
            calls["n"] += 1
            return SAMPLE
        w1 = W.fetch_weather(self.d, opener=opener)
        w2 = W.fetch_weather(self.d, opener=opener)
        self.assertEqual(w1["temp"], 18.4)
        self.assertEqual(calls["n"], 1, "second call should hit cache, not opener")
        self.assertEqual(w2["temp"], 18.4)

    def test_summary_phrases(self):
        self.assertIsInstance(W.summarize(0), str)
        self.assertIsInstance(W.summarize(61), str)

if __name__ == "__main__":
    unittest.main()