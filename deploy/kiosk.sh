#!/usr/bin/env bash
# Launch Chromium inside the signed-in desktop session.
set -u

if command -v xset >/dev/null 2>&1 && [ -n "${DISPLAY:-}" ]; then
  xset s off >/dev/null 2>&1 || true
  xset s noblank >/dev/null 2>&1 || true
  xset -dpms >/dev/null 2>&1 || true
fi

if command -v chromium-browser >/dev/null 2>&1; then
  CHROMIUM=chromium-browser
elif command -v chromium >/dev/null 2>&1; then
  CHROMIUM=chromium
else
  echo "Chromium is not installed."
  exit 1
fi

while true; do
  "$CHROMIUM" \
    --kiosk \
    --noerrdialogs \
    --disable-session-crashed-bubble \
    --disable-infobars \
    --autoplay-policy=no-user-gesture-required \
    --start-fullscreen \
    http://localhost:2849/
  echo "Chromium exited; watchdog restarting in 5s..."
  sleep 5
done
