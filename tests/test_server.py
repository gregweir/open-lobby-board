import unittest, os, tempfile, shutil, json, urllib.request
from http.client import HTTPConnection
import importlib.util

# Load server as a module so we can point it at a temp data dir.
def _load_server(data_dir, port):
    spec = importlib.util.spec_from_file_location("server_under_test", "server.py")
    mod = importlib.util.module_from_spec(spec)
    os.environ["OLB_DATA_DIR"] = data_dir
    os.environ["OLB_PORT"] = str(port)
    spec.loader.exec_module(mod)
    return mod

class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        # seed config with a known password
        from lib import config as CFG
        CFG.set_password(cls.d, "testpw")
        import server as _unused  # ensure module path works
        cls.mod = _load_server(cls.d, 2851)
        cls.mod.start_server(block=False)
    @classmethod
    def tearDownClass(cls):
        try: cls.mod.stop_server()
        except Exception: pass
        shutil.rmtree(cls.d)

    def _get(self, path, token=None):
        c = HTTPConnection("127.0.0.1", 2851, timeout=5)
        headers = {}
        if token: headers["Authorization"] = f"Bearer {token}"
        c.request("GET", path, headers=headers)
        r = c.getresponse(); body = r.read().decode()
        c.close(); return r.status, body

    def _post(self, path, payload, token=None):
        c = HTTPConnection("127.0.0.1", 2851, timeout=5)
        headers = {"Content-Type": "application/json"}
        if token: headers["Authorization"] = f"Bearer {token}"
        c.request("POST", path, json.dumps(payload), headers)
        r = c.getresponse(); body = r.read().decode()
        c.close(); return r.status, body

    def test_index_html(self):
        st, body = self._get("/")
        self.assertEqual(st, 200)
        self.assertIn("Open Lobby", body)

    def test_content_enriched_with_wifi_qr(self):
        st, body = self._get("/api/content")
        self.assertEqual(st, 200)
        obj = json.loads(body)
        self.assertIn("qrString", obj["wifi"])

    def test_login_wrong_password(self):
        st, _ = self._post("/api/login", {"password": "nope"})
        self.assertEqual(st, 401)

    def test_publish_requires_auth(self):
        st, _ = self._post("/api/publish", {}, token=None)
        self.assertEqual(st, 401)

    def test_login_draft_publish_flow(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/content")
        content = json.loads(body)
        self.assertEqual(content["welcome"]["headline"], "Welcome to Baddeck")
        content["welcome"]["headline"] = "Bonjour"
        st, _ = self._post("/api/draft", {"token": token, "content": content})
        self.assertEqual(st, 200)
        st, _ = self._post("/api/publish", {"token": token})
        self.assertEqual(st, 200)
        st, body = self._get("/api/content")
        self.assertEqual(json.loads(body)["welcome"]["headline"], "Bonjour")

    def test_draft_and_publish_preserve_background_fields(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/content")
        content = json.loads(body)
        content["backgroundColor"] = "#aabbcc"
        content["backgroundImage"] = "uploads/test.jpg"
        st, _ = self._post("/api/draft", {"token": token, "content": content})
        self.assertEqual(st, 200)
        st, _ = self._post("/api/publish", {"token": token})
        self.assertEqual(st, 200)
        st, body = self._get("/api/content")
        pub = json.loads(body)
        self.assertEqual(pub["backgroundColor"], "#aabbcc")
        self.assertEqual(pub["backgroundImage"], "uploads/test.jpg")

    def test_config_get_returns_sanitized_config(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/config", token)
        self.assertEqual(st, 200)
        obj = json.loads(body)
        self.assertIn("board_name", obj)
        self.assertNotIn("password_hash", obj)

    def test_config_post_updates_settings(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, _ = self._post("/api/config", {"token": token, "board_name": "Test Inn", "weather_lat": 45.0}, token)
        self.assertEqual(st, 200)
        st, body = self._get("/api/config", token)
        obj = json.loads(body)
        self.assertEqual(obj["board_name"], "Test Inn")
        self.assertEqual(obj["weather_lat"], 45.0)

    def test_image_upload_not_double_read(self):
        # Regression: /api/image must dispatch before the shared _read_json()
        # call in do_POST, so rfile is preserved for the multipart read.
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        # 1x1 transparent PNG.
        png = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00"
              b"\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDAT"
              b"x\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00"
              b"IEND\xaeB`\x82")
        boundary = "----olbboundary1234"
        body_bytes = (
            b"--" + boundary.encode() + b"\r\n"
            b'Content-Disposition: form-data; name="file"; filename="dot.png"\r\n'
            b"Content-Type: image/png\r\n\r\n"
            + png + b"\r\n"
            b"--" + boundary.encode() + b"--\r\n"
        )
        c = HTTPConnection("127.0.0.1", 2851, timeout=5)
        c.request("POST", "/api/image", body_bytes, {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Authorization": f"Bearer {token}",
        })
        r = c.getresponse(); resp = r.read().decode(); c.close()
        self.assertEqual(r.status, 200)
        obj = json.loads(resp)
        self.assertNotEqual(obj, {"error": "no file"})
        self.assertTrue(obj.get("ok"))
        self.assertIn("path", obj)

    def test_image_upload_rejects_non_image(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        boundary = "----testboundary"
        body_bytes = (
            b"--" + boundary.encode() + b"\r\n"
            b'Content-Disposition: form-data; name="file"; filename="text.txt"\r\n'
            b"Content-Type: text/plain\r\n\r\n"
            b"not an image\r\n"
            b"--" + boundary.encode() + b"--\r\n"
        )
        c = HTTPConnection("127.0.0.1", 2851, timeout=5)
        c.request("POST", "/api/image", body_bytes, {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Authorization": f"Bearer {token}",
        })
        r = c.getresponse(); resp = r.read().decode(); c.close()
        self.assertEqual(r.status, 415)

    def test_image_upload_rejects_spoofed_content_type(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        boundary = "----testboundary"
        body_bytes = (
            b"--" + boundary.encode() + b"\r\n"
            b'Content-Disposition: form-data; name="file"; filename="fake.png"\r\n'
            b"Content-Type: image/png\r\n\r\n"
            b"<script>alert('not an image')</script>\r\n"
            b"--" + boundary.encode() + b"--\r\n"
        )
        c = HTTPConnection("127.0.0.1", 2851, timeout=5)
        c.request("POST", "/api/image", body_bytes, {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Authorization": f"Bearer {token}",
        })
        r = c.getresponse(); r.read(); c.close()
        self.assertEqual(r.status, 415)

    def test_images_list_returns_bundled_and_uploads(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/images", token)
        self.assertEqual(st, 200)
        obj = json.loads(body)
        self.assertIn("bundled", obj)
        self.assertIn("uploads", obj)
        self.assertIsInstance(obj["bundled"], list)
        self.assertIsInstance(obj["uploads"], list)

    def test_health_returns_feed_status(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/health", token)
        self.assertEqual(st, 200)
        obj = json.loads(body)
        self.assertIn("boardName", obj)
        self.assertIn("weather", obj)
        self.assertIn("calendar", obj)
        self.assertIn("uptime", obj)

    def test_weather_and_calendar_endpoints_do_not_shadow_modules(self):
        original_fetch = self.mod.weather.fetch_weather
        self.mod.weather.fetch_weather = lambda _data_dir: {"temp": None, "ok": False}
        try:
            st, body = self._get("/api/weather")
            self.assertEqual(st, 200)
            self.assertIn("temp", json.loads(body))

            st, body = self._get("/api/calendar")
            self.assertEqual(st, 200)
            self.assertIn("events", json.loads(body))
        finally:
            self.mod.weather.fetch_weather = original_fetch

    def test_appearance_fields_round_trip(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/content")
        content = json.loads(body)
        content["theme"] = {"name": "slate", "colors": {"bg": "#222233"}}
        content["size"] = "L"
        content["weather"] = {"align": "center"}
        content["calendar"] = {"highlightToday": False, "pinned": [
            {"text": "Open Mic", "when": "Sat 8 PM", "show": True, "pinTop": True}]}
        st, _ = self._post("/api/draft", {"token": token, "content": content})
        self.assertEqual(st, 200)
        st, _ = self._post("/api/publish", {"token": token})
        self.assertEqual(st, 200)
        st, body = self._get("/api/content")
        pub = json.loads(body)
        self.assertEqual(pub["theme"]["name"], "slate")
        self.assertEqual(pub["size"], "L")
        self.assertEqual(pub["weather"]["align"], "center")
        self.assertEqual(pub["calendar"]["highlightToday"], False)
        self.assertEqual(len(pub["calendar"]["pinned"]), 1)

    def test_draft_rejects_invalid_size(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/content")
        content = json.loads(body)
        content["size"] = "Huge"
        st, body = self._post("/api/draft", {"token": token, "content": content})
        self.assertEqual(st, 400)

    def test_size_xxl_round_trip(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/content")
        content = json.loads(body)
        content["size"] = "XXL"
        st, _ = self._post("/api/draft", {"token": token, "content": content})
        self.assertEqual(st, 200)
        st, _ = self._post("/api/publish", {"token": token})
        self.assertEqual(st, 200)
        st, body = self._get("/api/content")
        self.assertEqual(json.loads(body)["size"], "XXL")

    def test_dining_long_desc_round_trip(self):
        st, body = self._post("/api/login", {"password": "testpw"})
        token = json.loads(body)["token"]
        st, body = self._get("/api/content")
        content = json.loads(body)
        content["dining"]["featureDescLong"] = "Line one\nLine two"
        st, _ = self._post("/api/draft", {"token": token, "content": content})
        self.assertEqual(st, 200)
        st, _ = self._post("/api/publish", {"token": token})
        self.assertEqual(st, 200)
        st, body = self._get("/api/content")
        self.assertEqual(json.loads(body)["dining"]["featureDescLong"], "Line one\nLine two")

if __name__ == "__main__":
    unittest.main()
