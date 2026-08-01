import unittest, os, tempfile, shutil
from lib import calendar as CAL

ICS = """BEGIN:VCALENDAR
BEGIN:VEVENT
SUMMARY:Community live music
DTSTART;TZID=America/Halifax:20260725T190000
DTEND;TZID=America/Halifax:20260725T220000
LOCATION:Village Hall
END:VEVENT
BEGIN:VEVENT
SUMMARY:Cabot Trail guided drive
DTSTART;VALUE=DATE:20260726
DTEND;VALUE=DATE:20260727
END:VEVENT
BEGIN:VEVENT
SUMMARY:Old past event
DTSTART;TZID=America/Halifax:20260720T090000
DTEND;TZID=America/Halifax:20260720T100000
END:VEVENT
END:VCALENDAR
"""

ICS_Z = """BEGIN:VCALENDAR
BEGIN:VEVENT
SUMMARY:UTC evening call
DTSTART:20260802T223000Z
DTEND:20260802T233000Z
LOCATION:Online
END:VEVENT
BEGIN:VEVENT
SUMMARY:Halifax lunch
DTSTART;TZID=America/Halifax:20260803T120000
DTEND;TZID=America/Halifax:20260803T130000
LOCATION:Main Hall
END:VEVENT
BEGIN:VEVENT
SUMMARY:Old cached event no tz
DTSTART:20250915T223000
DTEND:20250915T230000
END:VEVENT
END:VCALENDAR
"""

class TestCalendar(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def tearDown(self):
        shutil.rmtree(self.d)

    def test_parse_two_events(self):
        ev = CAL.parse_ics(ICS)
        self.assertEqual(len(ev), 3)
        self.assertEqual(ev[0]["summary"], "Community live music")
        self.assertFalse(ev[0]["all_day"])
        self.assertTrue(ev[1]["all_day"])
        self.assertEqual(ev[1]["start"], "2026-07-26")

    def test_filter_today_and_next_7_days(self):
        ev = CAL.parse_ics(ICS)
        out = CAL.filter_upcoming(ev, "2026-07-25T12:00:00", "America/Halifax", days=7)
        summaries = [e["summary"] for e in out]
        self.assertIn("Community live music", summaries)
        self.assertIn("Cabot Trail guided drive", summaries)
        self.assertNotIn("Old past event", summaries)

    def test_fetch_uses_cache(self):
        calls = {"n": 0}
        def opener(url):
            calls["n"] += 1
            return ICS
        r1 = CAL.fetch_calendar(self.d, "http://example/x.ics",
                                 now="2026-07-25T12:00:00", opener=opener)
        r2 = CAL.fetch_calendar(self.d, "http://example/x.ics",
                                 now="2026-07-25T12:00:00", opener=opener)
        self.assertTrue(r1["ok"])
        self.assertEqual(calls["n"], 1, "second call should hit cache")
        self.assertGreater(len(r1["events"]), 0)

    def test_fetch_bad_url_returns_empty_ok_false(self):
        def opener(url):
            raise RuntimeError("boom")
        r = CAL.fetch_calendar(self.d, "http://bad", now="2026-07-25T12:00:00", opener=opener)
        self.assertFalse(r["ok"])
        self.assertEqual(r["events"], [])

    def test_empty_ics(self):
        self.assertEqual(CAL.parse_ics("BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n"), [])


class TestCalendarTz(unittest.TestCase):
    def test_parse_preserves_tzid_and_z(self):
        ev = CAL.parse_ics(ICS_Z)
        utc = [e for e in ev if e["summary"] == "UTC evening call"][0]
        self.assertTrue(utc["start"].endswith("Z"))
        self.assertIsNone(utc["tz"])
        hal = [e for e in ev if e["summary"] == "Halifax lunch"][0]
        self.assertEqual(hal["start"], "20260803T120000")
        self.assertEqual(hal["tz"], "America/Halifax")

    def test_filter_includes_future_utc_event(self):
        ev = CAL.parse_ics(ICS_Z)
        out = CAL.filter_upcoming(ev, "2026-08-01T12:00:00-03:00", "America/Halifax", days=7)
        summaries = [e["summary"] for e in out]
        self.assertIn("UTC evening call", summaries)
        self.assertIn("Halifax lunch", summaries)
        self.assertNotIn("Old cached event no tz", summaries)

    def test_utc_event_shown_in_venue_timezone(self):
        ev = CAL.parse_ics(ICS_Z)
        out = CAL.filter_upcoming(ev, "2026-08-01T12:00:00-03:00", "America/Halifax", days=7)
        utc = [e for e in out if e["summary"] == "UTC evening call"][0]
        self.assertEqual(utc["start"], "2026-08-02")
        self.assertIn("7:30 PM", utc["when"])

    def test_old_cache_event_without_tz_still_parses(self):
        ev = CAL.parse_ics(ICS_Z)
        out = CAL.filter_upcoming(ev, "2026-08-01T12:00:00-03:00", "America/Halifax", days=7)
        self.assertNotIn("Old cached event no tz", [e["summary"] for e in out])


if __name__ == "__main__":
    unittest.main()
