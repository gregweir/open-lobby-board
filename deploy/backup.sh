#!/bin/bash
# Back up all editable content to a destination (USB stick or folder).
# Usage: ./backup.sh /media/usb  OR  ./backup.sh ~/open-lobby-backups
DEST="${1:-./backups}"
SRC="/opt/open-lobby-board"
mkdir -p "$DEST"
cp "$SRC"/data/*.json "$DEST"/ 2>/dev/null || true
cp -r "$SRC"/public/images "$DEST"/images 2>/dev/null || true
echo "Backed up content to $DEST"
echo "To restore: copy these files back into $SRC/data and $SRC/public/images, then: sudo systemctl restart open-lobby-board"