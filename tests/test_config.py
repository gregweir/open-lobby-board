import unittest, os, tempfile, shutil
from lib import config as CFG

class TestConfig(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def tearDown(self):
        shutil.rmtree(self.d)

    def test_hash_and_verify_roundtrip(self):
        h = CFG.hash_password("hunter2")
        self.assertNotEqual(h, "hunter2")
        self.assertTrue(CFG.verify_password("hunter2", h))
        self.assertFalse(CFG.verify_password("wrong", h))

    def test_config_file_mode_0600(self):
        CFG.set_password(self.d, "secret")
        cfg = CFG.load_config(self.d)
        self.assertTrue(CFG.verify_password("secret", cfg["password_hash"]))
        if os.name != "nt":
            mode = oct(os.stat(os.path.join(self.d, "config.json")).st_mode & 0o777)
            self.assertEqual(mode, oct(0o600))

    def test_default_config_has_ics_url_key(self):
        self.assertIn("ics_url", CFG.DEFAULT_CONFIG)

    def test_token_is_unique(self):
        self.assertNotEqual(CFG.make_token(), CFG.make_token())

if __name__ == "__main__":
    unittest.main()
