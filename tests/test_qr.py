import unittest
from lib.qr import wifi_qr_string, escape_wifi

class TestWifiQr(unittest.TestCase):
    def test_wpa(self):
        self.assertEqual(
            wifi_qr_string("GuestNetwork", "Secret123", "WPA"),
            "WIFI:T:WPA;S:GuestNetwork;P:Secret123;;",
        )
    def test_wpa2_maps_to_wpa(self):
        self.assertEqual(
            wifi_qr_string("GuestNetwork", "Secret123", "WPA2"),
            "WIFI:T:WPA;S:GuestNetwork;P:Secret123;;",
        )
    def test_open_network(self):
        self.assertEqual(
            wifi_qr_string("OpenNetwork", "", "None"),
            "WIFI:T:nopass;S:OpenNetwork;;",
        )
    def test_escapes_special_chars(self):
        # ; , " : \ must be backslash-escaped in values
        self.assertEqual(escape_wifi('a;b"c'), 'a\\;b\\"c')
        self.assertEqual(
            wifi_qr_string("Net;1", "P:\\,ass", "WPA"),
            "WIFI:T:WPA;S:Net\\;1;P:P\\:\\\\\\,ass;;",
        )
    def test_empty_ssid_still_well_formed(self):
        self.assertEqual(wifi_qr_string("", "", "None"), "WIFI:T:nopass;S:;;")

if __name__ == "__main__":
    unittest.main()