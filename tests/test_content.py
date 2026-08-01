import unittest, os, tempfile, copy
from lib import content as C

class TestContent(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def tearDown(self):
        import shutil; shutil.rmtree(self.d)

    def test_defaults_are_valid(self):
        self.assertEqual(C.validate(C.DEFAULT_CONTENT), [])

    def test_validate_catches_missing_key(self):
        bad = copy.deepcopy(C.DEFAULT_CONTENT)
        del bad["welcome"]
        self.assertIn("welcome missing", " ".join(C.validate(bad)))

    def test_ensure_files_seeds_missing(self):
        C.ensure_files(self.d)
        self.assertTrue(os.path.exists(os.path.join(self.d, "published.json")))
        pub = C.load_published(self.d)
        self.assertEqual(pub["welcome"]["headline"],
                         C.DEFAULT_CONTENT["welcome"]["headline"])

    def test_atomic_write_does_not_corrupt_on_replace(self):
        p = os.path.join(self.d, "x.json")
        C.atomic_write(p, '{"a":1}')
        with open(p) as f: self.assertEqual(f.read(), '{"a":1}')
        # no temp files left behind
        self.assertEqual([n for n in os.listdir(self.d) if n.endswith(".tmp")], [])
        if os.name != "nt":
            mode = oct(os.stat(p).st_mode & 0o777)
            self.assertEqual(mode, oct(0o600))

    def test_save_and_load_draft_falls_back_to_published(self):
        C.ensure_files(self.d)
        # no draft yet -> returns published
        d = C.load_draft(self.d)
        self.assertEqual(d["welcome"]["headline"],
                         C.DEFAULT_CONTENT["welcome"]["headline"])
        C.save_draft(self.d, d)
        d2 = C.load_draft(self.d)
        self.assertEqual(d2["welcome"]["headline"],
                         C.DEFAULT_CONTENT["welcome"]["headline"])

    def test_publish_promotes_draft_and_backs_up(self):
        C.ensure_files(self.d)
        draft = C.load_draft(self.d)
        draft["welcome"]["headline"] = "Hola"
        C.save_draft(self.d, draft)
        pub = C.publish(self.d)
        self.assertEqual(pub["welcome"]["headline"], "Hola")
        self.assertEqual(pub["version"], 2)  # seeded version was 1
        self.assertIn("publishedAt", pub)
        # backup now holds the previous published content
        back = C.load_published(self.d)  # current published == Hola
        self.assertEqual(back["welcome"]["headline"], "Hola")
        with open(os.path.join(self.d, "backup.json")) as f:
            import json
            self.assertEqual(json.load(f)["welcome"]["headline"],
                             C.DEFAULT_CONTENT["welcome"]["headline"])

    def test_restore_brings_back_previous(self):
        C.ensure_files(self.d)
        draft = C.load_draft(self.d)
        draft["welcome"]["headline"] = "Hola"
        C.save_draft(self.d, draft)
        C.publish(self.d)
        C.restore(self.d)
        self.assertEqual(C.load_published(self.d)["welcome"]["headline"],
                         C.DEFAULT_CONTENT["welcome"]["headline"])

    def test_atomic_write_recovers_if_target_missing(self):
        p = os.path.join(self.d, "sub", "y.json")
        os.mkdir(os.path.join(self.d, "sub"))
        C.atomic_write(p, "{}")
        with open(p) as f: self.assertEqual(f.read(), "{}")

class TestAppearance(unittest.TestCase):
    def test_default_content_has_background_fields(self):
        defaults = C.DEFAULT_CONTENT
        assert "backgroundColor" in defaults
        assert defaults["backgroundColor"] == "#e6f0f5"
        assert "backgroundImage" in defaults
        assert defaults["backgroundImage"] == ""

    def test_defaults_have_appearance_fields(self):
        c = C.DEFAULT_CONTENT
        assert c["theme"]["name"] == "coastal"
        assert c["size"] == "M"
        assert c["weather"]["align"] == "left"
        assert c["calendar"]["highlightToday"] is True
        assert c["calendar"]["pinned"] == []
        assert C.validate(C.DEFAULT_CONTENT) == []

    def test_validate_rejects_bad_size_and_align(self):
        c = copy.deepcopy(C.DEFAULT_CONTENT)
        c["size"] = "Huge"
        assert "size" in " ".join(C.validate(c))
        c = copy.deepcopy(C.DEFAULT_CONTENT)
        c["weather"] = {"align": "diagonal"}
        assert "weather.align" in " ".join(C.validate(c))

    def test_validate_rejects_bad_theme_name(self):
        c = copy.deepcopy(C.DEFAULT_CONTENT)
        c["theme"] = {"name": "nope", "colors": {}}
        assert "theme.name" in " ".join(C.validate(c))

    def test_validate_caps_pinned(self):
        c = copy.deepcopy(C.DEFAULT_CONTENT)
        c["calendar"] = {"highlightToday": True,
                         "pinned": [{"text": "x", "when": "", "show": True, "pinTop": True}] * 9}
        assert "calendar.pinned" in " ".join(C.validate(c))

    def test_old_content_without_appearance_still_valid(self):
        c = copy.deepcopy(C.DEFAULT_CONTENT)
        for k in ("theme", "size", "weather", "calendar"):
            del c[k]
        assert C.validate(c) == []

    def test_validate_accepts_xxl(self):
        assert "XXL" in C.SIZES
        c = copy.deepcopy(C.DEFAULT_CONTENT)
        c["size"] = "XXL"
        assert C.validate(c) == []

    def test_defaults_have_dining_long_desc(self):
        assert C.DEFAULT_CONTENT["dining"]["featureDescLong"] == ""
        assert C.validate(C.DEFAULT_CONTENT) == []


if __name__ == "__main__":
    unittest.main()
