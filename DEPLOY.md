# Raspberry Pi deployment

These instructions are written for a small hotel or venue using one Raspberry Pi and one lobby display.

## What you need

- Raspberry Pi 4 or 5
- 16 GB or larger microSD card
- Raspberry Pi power supply
- HDMI cable and lobby display
- A trusted, non-routable local network
- A phone or computer on that same network for staff editing

## 1. Prepare Raspberry Pi OS

1. Install **Raspberry Pi Imager** on another computer.
2. Choose **Raspberry Pi OS with Desktop**.
3. In Imager's customization settings:
   - set the hostname to `open-lobby`;
   - create an administrator username and password;
   - configure the local Wi-Fi if needed;
   - set the correct locale and timezone.
4. Write the image to the microSD card.
5. Put the card in the Pi, connect HDMI, and boot it.
6. Apply any operating-system updates offered on first boot.
7. Confirm the Pi is configured to boot to the desktop automatically. If needed, run `sudo raspi-config`, open **System Options**, and enable desktop autologin for the local display account.

The `open-lobby` hostname is what makes `http://open-lobby.local:2849/` work on networks that support mDNS. The Pi's IP address can always be used instead.

## 2. Confirm the network boundary

Open Lobby Board is designed for a private, non-routable subnet. Do not configure router port forwarding, a public reverse proxy, or an Internet-facing firewall rule for port `2849`.

The display endpoint is intentionally readable by devices on the subnet. If you configure a guest Wi-Fi QR code, its credentials are part of that published display data. Use only a guest network credential that guests are already allowed to receive.

## 3. Install

On the Pi desktop, open Terminal and run:

```bash
curl -fsSL https://raw.githubusercontent.com/gregweir/open-lobby-board/main/deploy/install.sh | sudo bash
```

The installer obtains the current source when necessary, copies it to `/opt/open-lobby-board`, creates an unprivileged `openlobby` service user, enables the server service, and adds the kiosk to the desktop account's autostart folder.

## 4. Set the staff password

Run:

```bash
cd /opt/open-lobby-board
sudo -u openlobby python3 setup.py
```

Choose a strong password that is not reused for email, reservations, locks, routers, staff accounts, or other hotel systems.

## 5. Reboot and open the editor

```bash
sudo reboot
```

After the Pi restarts:

- the lobby display should open automatically;
- staff can open `http://open-lobby.local:2849/staff`;
- if `.local` does not resolve, run `hostname -I` on the Pi and use `http://<pi-address>:2849/staff`.

## 6. Configure the board

From the staff editor:

1. Set the board name and welcome text.
2. Replace the sample images with your own images.
3. Add a menu link if desired.
4. Add only the guest Wi-Fi network, never a staff or operations network.
5. Set weather coordinates and timezone.
6. Add an optional calendar ICS feed.
7. Preview the board and publish.

Do not use the important-information banner as an emergency notification system.

## Updating

The project does not provide unattended updates. Back up `data/` and `public/images/uploads/`, then rerun the installation command to copy the current release over the application files. The installer preserves runtime data and uploaded images.

## Backup

Connect a USB drive or choose another local destination:

```bash
cd /opt/open-lobby-board
sudo -u openlobby deploy/backup.sh /media/usb/open-lobby-backup
```

The backup can contain a password hash, guest Wi-Fi password, and private calendar URL. Store it accordingly.

## Troubleshooting

### The display does not start

```bash
systemctl status open-lobby-board
journalctl -u open-lobby-board -n 100
```

### Staff cannot reach the editor

- Confirm the phone or computer is on the same subnet as the Pi.
- Try the Pi's IP address from `hostname -I`.
- Confirm port `2849` has not been blocked between local clients.
- Do not solve this by exposing the port to the Internet.

### The screen goes blank

- Disable the television's automatic power-off or eco timer.
- Confirm Chromium is installed.
- Confirm the Pi booted into the desktop account and that `~/.config/autostart/open-lobby-kiosk.desktop` exists.

### The password is lost

Set a new one locally on the Pi:

```bash
cd /opt/open-lobby-board
sudo -u openlobby python3 setup.py
```

## Support expectations

Open Lobby Board is provided as-is. There is no guaranteed installation assistance, operational support, security monitoring, update schedule, or recovery service.
