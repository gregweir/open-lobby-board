"""JSON file store for the welcome board. The only writer to the data dir."""
import json, os, tempfile, datetime, copy

THEME_NAMES = ["coastal", "warm-inn", "slate", "light"]
SIZES = ["S", "M", "L", "XL", "XXL"]
ALIGNS = ["left", "center", "right"]
COASTAL_COLORS = {"bg": "#e6f0f5", "cardBg": "#ffffff", "ink": "#222222",
                  "slate": "#2b3a42", "sea": "#5d7d7a", "brass": "#b08d4f", "muted": "#6b6b6b"}

DEFAULT_CONTENT = {
    "version": 1,
    "publishedAt": None,
    "welcome": {"headline": "Welcome to Baddeck",
                "subheadline": "Nova Scotia"},
    "heroImage": "coastal-harbour.jpg",
    "emergency": {"on": False, "text": ""},
    "dining": {"title": "Today's Feature", "featureName": "Ask about today's special",
               "featureDesc": "", "featureDescLong": "", "featurePrice": "", "hours": "Hours available at the front desk"},
    "menuQr": {"url": "", "label": "Scan for Full Menu",
               "subtitle": "View the full menu on your phone", "show": False},
    "wifi": {"ssid": "", "password": "", "security": "WPA", "show": True},
    "notices": [{"text": "Check-out information is available at the front desk.", "show": True},
                {"text": "", "show": False}, {"text": "", "show": False}],
    "highlights": [
        {"title": "Cabot Trail", "text": "A world-renowned scenic drive.", "image": "coastal-road.jpg", "show": True},
        {"title": "Bras d'Or Lake", "text": "Explore Cape Breton's inland sea.", "image": "rocky-beach.jpg", "show": True},
        {"title": "Alexander Graham Bell Museum", "text": "Walk to this Baddeck landmark.", "image": "", "show": True},
        {"title": "", "text": "", "image": "", "show": False},
        {"title": "", "text": "", "image": "", "show": False},
        {"title": "", "text": "", "image": "", "show": False},
    ],
    "sections": {"welcome": True, "weather": True, "calendar": True,
                  "dining": True, "highlights": True, "guestInfo": True, "qr": True},
    "rotationSeconds": 15,
    "backgroundColor": "#e6f0f5",
    "backgroundImage": "",
    "theme": {"name": "coastal", "colors": dict(COASTAL_COLORS)},
    "size": "M",
    "weather": {"align": "left"},
    "calendar": {"highlightToday": True, "pinned": []},
}

REQUIRED_KEYS = ["version", "publishedAt", "welcome", "heroImage", "emergency",
                 "dining", "menuQr", "wifi", "notices", "highlights", "sections",
                 "rotationSeconds"]

def validate(content: dict) -> list:
    problems = []
    for k in REQUIRED_KEYS:
        if k not in content:
            problems.append(f"{k} missing")
    if not isinstance(content.get("notices", []), list) or len(content.get("notices", [])) > 3:
        problems.append("notices must be a list of up to 3")
    if not isinstance(content.get("highlights", []), list) or len(content.get("highlights", [])) > 6:
        problems.append("highlights must be a list of up to 6")
    rs = content.get("rotationSeconds", 15)
    if not isinstance(rs, int) or not (10 <= rs <= 20):
        problems.append("rotationSeconds must be an int 10-20")
    if "theme" in content:
        th = content["theme"]
        if not isinstance(th, dict) or th.get("name") not in THEME_NAMES:
            problems.append("theme.name invalid")
        elif not isinstance(th.get("colors", {}), dict):
            problems.append("theme.colors must be an object")
    if "size" in content and content["size"] not in SIZES:
        problems.append("size must be one of " + ",".join(SIZES))
    if "weather" in content:
        wf = content["weather"]
        if not isinstance(wf, dict) or wf.get("align", "left") not in ALIGNS:
            problems.append("weather.align invalid")
    if "calendar" in content:
        cal = content["calendar"]
        if not isinstance(cal, dict):
            problems.append("calendar must be an object")
        elif not isinstance(cal.get("pinned", []), list) or len(cal.get("pinned", [])) > 8:
            problems.append("calendar.pinned must be a list of up to 8")
    return problems

def atomic_write(path: str, text: str) -> None:
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except Exception:
        try: os.unlink(tmp)
        except OSError: pass
        raise

def _write_json(path, obj):
    atomic_write(path, json.dumps(obj, indent=2, ensure_ascii=False))

def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def _pub_path(d): return os.path.join(d, "published.json")
def _draft_path(d): return os.path.join(d, "draft.json")
def _backup_path(d): return os.path.join(d, "backup.json")

def ensure_files(data_dir: str) -> None:
    os.makedirs(data_dir, exist_ok=True)
    if not os.path.exists(_pub_path(data_dir)):
        _write_json(_pub_path(data_dir), copy.deepcopy(DEFAULT_CONTENT))
    if not os.path.exists(_backup_path(data_dir)):
        _write_json(_backup_path(data_dir), copy.deepcopy(DEFAULT_CONTENT))
    # draft is optional; only created on save_draft

def load_published(data_dir: str) -> dict:
    try:
        return _read_json(_pub_path(data_dir))
    except (FileNotFoundError, json.JSONDecodeError):
        # auto-recover from backup if published is corrupt/missing
        try:
            obj = _read_json(_backup_path(data_dir))
            _write_json(_pub_path(data_dir), obj)
            return obj
        except Exception:
            return copy.deepcopy(DEFAULT_CONTENT)

def load_draft(data_dir: str) -> dict:
    try:
        return _read_json(_draft_path(data_dir))
    except (FileNotFoundError, json.JSONDecodeError):
        return load_published(data_dir)

def save_draft(data_dir: str, content: dict) -> None:
    _write_json(_draft_path(data_dir), content)

def publish(data_dir: str) -> dict:
    draft = load_draft(data_dir)
    prev = load_published(data_dir)
    draft = copy.deepcopy(draft)
    draft["version"] = int(prev.get("version", 1)) + 1
    draft["publishedAt"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write_json(_backup_path(data_dir), prev)
    _write_json(_pub_path(data_dir), draft)
    return draft

def restore(data_dir: str) -> dict:
    back = _read_json(_backup_path(data_dir))
    back = copy.deepcopy(back)
    back["version"] = int(back.get("version", 1)) + 1
    back["publishedAt"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write_json(_pub_path(data_dir), back)
    return back
