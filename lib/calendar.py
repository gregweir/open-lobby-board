"""Google ICS parser + fetch with 5-min cache. Browser never calls the feed directly."""
import json, os, time, urllib.request, datetime
import lib.config as config

CACHE_TTL = 300  # 5 minutes

def _unfold(text: str) -> str:
    # RFC 5545 line folding: lines ending with \r\n followed by a space/tab continue
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    out = []
    for line in text.split("\n"):
        if line[:1] in (" ", "\t") and out:
            out[-1] += line[1:]
        else:
            out.append(line)
    return out

def _parse_dt(value, params):
    all_day = params.get("VALUE") == "DATE"
    if all_day:
        # normalize YYYYMMDD -> YYYY-MM-DD for display/consistency
        value = f"{value[:4]}-{value[4:6]}-{value[6:8]}"
    return value, all_day

def parse_ics(text: str) -> list:
    lines = _unfold(text)
    events = []
    cur = None
    for line in lines:
        if line == "BEGIN:VEVENT":
            cur = {"summary": "", "start": None, "end": None,
                   "all_day": False, "location": ""}
        elif line == "END:VEVENT":
            if cur is not None and cur["start"]:
                events.append(cur)
            cur = None
        elif cur is not None and ":" in line:
            key, _, value = line.partition(":")
            name, _, params_str = key.partition(";")
            params = {}
            for p in params_str.split(";"):
                if "=" in p:
                    k, v = p.split("=", 1)
                    params[k] = v
            name = name.upper()
            if name == "SUMMARY":
                cur["summary"] = value
            elif name == "LOCATION":
                cur["location"] = value
            elif name in ("DTSTART", "DTEND"):
                v, all_day = _parse_dt(value, params)
                if name == "DTSTART":
                    cur["start"] = v
                    cur["all_day"] = all_day
                else:
                    cur["end"] = v
    return events

def _tzinfo(tz):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(tz)
    except Exception:
        return datetime.timezone.utc

def _to_dt(s, all_day, tz):
    z = _tzinfo(tz)
    if all_day:
        return datetime.datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=z)
    # Treat feed times as the configured zone, falling back to UTC when the
    # platform does not have an IANA timezone database.
    return datetime.datetime.strptime(s, "%Y%m%dT%H%M%S").replace(tzinfo=z)

def filter_upcoming(events, now_iso, tz, days=7):
    now = datetime.datetime.fromisoformat(now_iso)
    z = _tzinfo(tz)
    now = now.replace(tzinfo=z) if now.tzinfo is None else now.astimezone(z)
    horizon = now + datetime.timedelta(days=days)
    out = []
    for e in events:
        try:
            start = _to_dt(e["start"], e["all_day"], tz)
        except Exception:
            continue
        end = start
        if e["end"]:
            try:
                end = _to_dt(e["end"], e["all_day"], tz)
            except Exception:
                end = start
        if end < now:
            continue  # past-today event
        if start.date() > horizon.date():
            continue
        if e["all_day"]:
            when = start.strftime("%a %b %d").lstrip("0").replace(" 0", " ")
        else:
            hour = start.strftime("%I").lstrip("0") or "0"
            when = f"{start.strftime('%a %b %d')}, {hour}:{start.strftime('%M %p')}"
        out.append({"summary": e["summary"], "when": when,
                    "start": start.date().isoformat(), "all_day": e["all_day"],
                    "location": e["location"]})
    out.sort(key=lambda x: x["start"])
    return out

def _default_opener(url):
    req = urllib.request.Request(url, headers={"User-Agent": "open-lobby-board/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8")

def _cache_path(data_dir):
    return os.path.join(data_dir, "calendar-cache.json")

def fetch_calendar(data_dir, ics_url, now=None, opener=None) -> dict:
    opener = opener or _default_opener
    now = now or datetime.datetime.now(datetime.timezone.utc).isoformat()
    cfg = config.load_config(data_dir)
    tz = cfg.get("cal_tz", "America/Halifax")
    p = _cache_path(data_dir)
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                cache = json.load(f)
            if time.time() - cache.get("fetchedAt", 0) < CACHE_TTL:
                return {"events": filter_upcoming(cache["events"], now, cache.get("tz", tz)),
                        "fetchedAt": cache["fetchedAt"], "ok": True}
        except Exception:
            pass
    if not ics_url:
        return {"events": [], "fetchedAt": None, "ok": False}
    try:
        text = opener(ics_url)
        events = parse_ics(text)
        result = {"events": filter_upcoming(events, now, tz), "fetchedAt": time.time(), "ok": True}
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"fetchedAt": time.time(), "events": events, "tz": tz}, f)
        os.replace(tmp, p)
        return result
    except Exception:
        # serve stale if possible
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    cache = json.load(f)
                return {"events": filter_upcoming(cache["events"], now, cache.get("tz", tz)),
                        "fetchedAt": cache["fetchedAt"], "ok": True, "stale": True}
            except Exception:
                pass
        return {"events": [], "fetchedAt": None, "ok": False}
