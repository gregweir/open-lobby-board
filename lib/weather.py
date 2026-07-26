"""Open-Meteo weather, cached 10 min. Browser never calls this directly."""
import json, os, time, urllib.request
import lib.config as config

CACHE_TTL = 600  # 10 minutes

# WMO weather interpretation codes (subset)
WMO_CODE = {
    0:  {"label": "Clear sky",        "icon": "sun"},
    1:  {"label": "Mainly clear",      "icon": "sun-cloud"},
    2:  {"label": "Partly cloudy",     "icon": "cloud-sun"},
    3:  {"label": "Overcast",          "icon": "cloud"},
    45: {"label": "Fog",               "icon": "fog"},
    48: {"label": "Rime fog",          "icon": "fog"},
    51: {"label": "Light drizzle",     "icon": "drizzle"},
    53: {"label": "Drizzle",           "icon": "drizzle"},
    55: {"label": "Heavy drizzle",     "icon": "drizzle"},
    61: {"label": "Slight rain",       "icon": "rain"},
    63: {"label": "Rain",              "icon": "rain"},
    65: {"label": "Heavy rain",        "icon": "rain"},
    71: {"label": "Slight snow",      "icon": "snow"},
    73: {"label": "Snow",              "icon": "snow"},
    75: {"label": "Heavy snow",       "icon": "snow"},
    80: {"label": "Rain showers",     "icon": "showers"},
    81: {"label": "Rain showers",     "icon": "showers"},
    82: {"label": "Heavy showers",    "icon": "showers"},
    95: {"label": "Thunderstorm",     "icon": "storm"},
    96: {"label": "Storm + hail",     "icon": "storm"},
    99: {"label": "Storm + hail",     "icon": "storm"},
}

def summarize(code: int) -> str:
    if code in (0, 1):
        return "A beautiful day to explore."
    if code in (2, 3):
        return "Mild and pleasant for a walk."
    if code in (51, 53, 55, 61, 63, 65, 80, 81, 82):
        return "Pack a jacket — rain about today."
    if code in (71, 73, 75):
        return "Snow today — drive with care."
    if code in (45, 48):
        return "Foggy — allow extra time if heading out."
    if code in (95, 96, 99):
        return "Storms nearby — best to stay cozy."
    return "Check conditions before heading out."

def parse_weather(raw: dict) -> dict:
    cur = raw["current"]
    daily = raw["daily"]
    code = cur["weather_code"]
    cond = WMO_CODE.get(code, {"label": "—", "icon": "cloud"})["label"]
    forecast = []
    times = daily["time"]
    for i in range(1, min(4, len(times))):
        c = daily["weather_code"][i]
        forecast.append({
            "date": times[i],
            "high": daily["temperature_2m_max"][i],
            "low": daily["temperature_2m_min"][i],
            "code": c,
            "icon": WMO_CODE.get(c, {"icon": "cloud"})["icon"],
            "label": WMO_CODE.get(c, {"label": "—"})["label"],
        })
    return {
        "temp": cur["temperature_2m"],
        "feels": cur["apparent_temperature"],
        "code": code,
        "condition": cond,
        "icon": WMO_CODE.get(code, {"icon": "cloud"})["icon"],
        "high": daily["temperature_2m_max"][0],
        "low": daily["temperature_2m_min"][0],
        "summary": summarize(code),
        "forecast": forecast,
    }

def _default_opener(url):
    req = urllib.request.Request(url, headers={"User-Agent": "open-lobby-board/1.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))

def _cache_path(data_dir):
    return os.path.join(data_dir, "weather-cache.json")

def fetch_weather(data_dir: str, opener=None) -> dict:
    opener = opener or _default_opener
    cfg = config.load_config(data_dir)
    lat = cfg.get("weather_lat", 46.10)
    lon = cfg.get("weather_lon", -60.75)
    tz = cfg.get("cal_tz", "America/Halifax")
    forecast_url = ("https://api.open-meteo.com/v1/forecast"
                    f"?latitude={lat}&longitude={lon}"
                    "&current=temperature_2m,weather_code,apparent_temperature"
                    "&daily=temperature_2m_max,temperature_2m_min,weather_code"
                    f"&timezone={tz}&forecast_days=4")
    p = _cache_path(data_dir)
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                cache = json.load(f)
            if time.time() - cache.get("fetchedAt", 0) < CACHE_TTL:
                return cache["data"]
        except Exception:
            pass
    try:
        raw = opener(forecast_url)
        data = parse_weather(raw)
    except Exception:
        # serve stale if we have it, else a minimal placeholder
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    return json.load(f)["data"]
            except Exception:
                pass
        return {"temp": None, "feels": None, "code": None,
                "condition": "Weather unavailable", "icon": "cloud",
                "high": None, "low": None, "summary": "", "forecast": [], "stale": True}
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"fetchedAt": time.time(), "data": data}, f)
    os.replace(tmp, p)
    return data