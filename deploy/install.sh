#!/usr/bin/env bash
set -euo pipefail

REPOSITORY="https://github.com/gregweir/open-lobby-board.git"
DEST="/opt/open-lobby-board"
TEMP_DIR=""

cleanup() {
  if [ -n "$TEMP_DIR" ] && [ -d "$TEMP_DIR" ]; then
    rm -rf -- "$TEMP_DIR"
  fi
}
trap cleanup EXIT

if [ "$(id -u)" -ne 0 ]; then
  echo "Run this installer with sudo."
  exit 1
fi

SCRIPT_PATH="${BASH_SOURCE[0]:-}"
SCRIPT_DIR="$(cd "$(dirname "$SCRIPT_PATH")" && pwd)"
LOCAL_SOURCE="$(cd "$SCRIPT_DIR/.." && pwd)"

if [ -f "$LOCAL_SOURCE/server.py" ] && [ -d "$LOCAL_SOURCE/public" ]; then
  SOURCE="$LOCAL_SOURCE"
else
  if ! command -v git >/dev/null 2>&1; then
    echo "Git is required. Install it with: sudo apt install git"
    exit 1
  fi
  TEMP_DIR="$(mktemp -d)"
  git clone --depth 1 "$REPOSITORY" "$TEMP_DIR/source"
  SOURCE="$TEMP_DIR/source"
fi

if ! command -v rsync >/dev/null 2>&1; then
  echo "rsync is required. Install it with: sudo apt install rsync"
  exit 1
fi

if ! command -v chromium-browser >/dev/null 2>&1 \
   && ! command -v chromium >/dev/null 2>&1; then
  echo "Chromium is required. Install it with: sudo apt install chromium"
  exit 1
fi

DESKTOP_USER="${SUDO_USER:-}"
if [ -z "$DESKTOP_USER" ] || [ "$DESKTOP_USER" = "root" ]; then
  DESKTOP_USER="$(getent passwd 1000 | cut -d: -f1)"
fi
if [ -z "$DESKTOP_USER" ]; then
  echo "Could not identify the desktop user. Run with sudo from the Pi desktop account."
  exit 1
fi

DESKTOP_HOME="$(getent passwd "$DESKTOP_USER" | cut -d: -f6)"
if [ -z "$DESKTOP_HOME" ] || [ ! -d "$DESKTOP_HOME" ]; then
  echo "Could not find the desktop home directory for $DESKTOP_USER."
  exit 1
fi

if ! id openlobby >/dev/null 2>&1; then
  useradd --create-home --shell /usr/sbin/nologin openlobby
fi

echo "Installing Open Lobby Board to $DEST"
mkdir -p "$DEST"
rsync -a \
  --exclude ".git/" \
  --exclude "data/" \
  --exclude "public/images/uploads/" \
  "$SOURCE/" "$DEST/"

mkdir -p "$DEST/data" "$DEST/public/images/uploads"
chown -R openlobby:openlobby "$DEST"
chmod 755 "$DEST"
chmod 700 "$DEST/data" "$DEST/public/images/uploads"

install -m 0644 "$DEST/deploy/open-lobby-board.service" \
  /etc/systemd/system/open-lobby-board.service
systemctl daemon-reload
systemctl enable open-lobby-board.service
systemctl restart open-lobby-board.service

AUTOSTART_DIR="$DESKTOP_HOME/.config/autostart"
mkdir -p "$AUTOSTART_DIR"
install -m 0644 "$DEST/deploy/open-lobby-kiosk.desktop" \
  "$AUTOSTART_DIR/open-lobby-kiosk.desktop"
chown "$DESKTOP_USER:$DESKTOP_USER" \
  "$AUTOSTART_DIR" "$AUTOSTART_DIR/open-lobby-kiosk.desktop"

# Remove the earlier system-level kiosk service if upgrading from a preview build.
systemctl disable --now open-lobby-kiosk.service >/dev/null 2>&1 || true
rm -f /etc/systemd/system/open-lobby-kiosk.service
systemctl daemon-reload

echo
echo "Installation complete."
echo "Next:"
echo "  cd $DEST"
echo "  sudo -u openlobby python3 setup.py"
echo "  sudo reboot"
echo
echo "Staff editor: http://open-lobby.local:2849/staff"
echo "If that name does not resolve, use the Pi address reported by: hostname -I"
