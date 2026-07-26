"""config.json + password hashing. config.json is the only place secrets live."""
import json, os, hashlib, secrets, tempfile

DEFAULT_CONFIG = {
    "password_hash": "",
    "ics_url": "",
    "cal_tz": "America/Halifax",
    "weather_lat": 46.10,
    "weather_lon": -60.75,
    "board_name": "Open Lobby Board"
}

def _path(d): return os.path.join(d, "config.json")

def hash_password(plain: str) -> str:
    salt = secrets.token_bytes(16)
    iterations = 200_000
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"

def verify_password(plain: str, stored: str) -> bool:
    try:
        algo, iters, salt_hex, hash_hex = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"),
                                 bytes.fromhex(salt_hex), int(iters))
        return secrets.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False

def load_config(data_dir: str) -> dict:
    p = _path(data_dir)
    if not os.path.exists(p):
        return dict(DEFAULT_CONFIG)
    with open(p, encoding="utf-8") as f:
        cfg = json.load(f)
    for k, v in DEFAULT_CONFIG.items():
        cfg.setdefault(k, v)
    return cfg

def save_config(data_dir: str, cfg: dict) -> None:
    d = os.path.abspath(data_dir)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        os.chmod(tmp, 0o600)
        os.replace(tmp, _path(data_dir))
    except Exception:
        try: os.unlink(tmp)
        except OSError: pass
        raise

def set_password(data_dir: str, plain: str) -> None:
    cfg = load_config(data_dir)
    cfg["password_hash"] = hash_password(plain)
    save_config(data_dir, cfg)

def make_token() -> str:
    return secrets.token_urlsafe(32)