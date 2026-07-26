"""QR payload string builders. The only place the WIFI: format lives."""

_SPECIAL = set(';,"\\:')

def escape_wifi(value: str) -> str:
    """Escape characters that are special in a WIFI: QR payload."""
    out = []
    for ch in value:
        if ch in _SPECIAL:
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)

def wifi_qr_string(ssid: str, password: str, security: str) -> str:
    """Build a WIFI: QR payload. WPA and WPA2 both map to T:WPA; open = nopass."""
    sec = security.strip().upper() if security else "NOPASS"
    if sec in ("WPA", "WPA2", "WPA3"):
        t = "WPA"
    elif sec in ("WEP",):
        t = "WEP"
    else:
        t = "nopass"
    s = escape_wifi(ssid or "")
    if t == "nopass":
        return f"WIFI:T:nopass;S:{s};;"
    p = escape_wifi(password or "")
    return f"WIFI:T:{t};S:{s};P:{p};;"