# Open Lobby Board

A small, local-first welcome board for hotels, inns, B&Bs, restaurants, event venues, and other reception spaces. It runs on a Raspberry Pi connected to a lobby display. Staff update the board from a phone or computer on the same local network.

There is no subscription, cloud account, advertising service, or hosted dependency. The application uses Python's standard library, plain HTML/CSS/JavaScript, local JSON files, and a bundled QR-code generator.

## Project status

Open Lobby Board is an open-source example project, not a managed service or supported Tartanleaf product. It is provided as-is, without warranty, guaranteed support, uptime commitments, security monitoring, or a promise of future development.

It is intended for welcome information and local display use. It is **not** an access-control system, booking system, payment system, emergency-alert system, or guest-record system. Do not store guest personal information, door or lock codes, payment data, staff-network credentials, or private operational information in it.

## Origin

Open Lobby Board was developed by **Greg Weir** for **Gisele's Inn in Baddeck, Nova Scotia**, then generalized for other small hospitality businesses that need a simple, non-subscription lobby display.

It is released as open source by **Tartanleaf.com Inc.** as a practical example of making useful technology understandable and locally controlled. It is not sold or operated as a Tartanleaf product.

The default sample content remains set in Baddeck to acknowledge where the project was developed. The bundled photographs are fictional hospitality and Atlantic-coast scenes created for this example; they are not photographs from Gisele's Inn or its website.

![Open Lobby Board running at Gisele's Inn in Baddeck, with the guest-network QR replaced by a redacted example](docs/images/open-lobby-board-giseles-public-safe.jpg)

*Open Lobby Board running at Gisele's Inn in Baddeck, Nova Scotia. The guest-network QR in this publication image encodes only the word `redacted`; no guest-network credential is included.*

See this project alongside Tartanleaf's other community software on the [Tartanleaf Tools page](https://www.tartanleaf.com/tools/?utm_source=github&utm_medium=referral&utm_campaign=open_lobby_board&utm_content=readme_origin).

## Network model

- **Lobby display:** `http://localhost:2849/`
- **Staff editor:** `http://open-lobby.local:2849/staff`

The application is designed for a trusted, non-routable local subnet shared by the Raspberry Pi and staff devices. It deliberately uses plain HTTP and does not provide Internet-grade authentication, TLS, user accounts, audit logs, or intrusion protection.

Do not expose port `2849` to the public Internet. Anyone who can reach the display endpoint on the local network can read the published lobby content, including a configured guest Wi-Fi QR code. The staff editor is protected by one shared password, but network isolation remains part of the security boundary.

See [SECURITY.md](SECURITY.md) for the complete deployment assumptions.

## Quick installation

Start with Raspberry Pi OS with Desktop. Set the Pi hostname to `open-lobby`, connect it to the private local network, open Terminal, and run:

```bash
curl -fsSL https://raw.githubusercontent.com/gregweir/open-lobby-board/main/deploy/install.sh | sudo bash
```

Then set the staff password and reboot:

```bash
cd /opt/open-lobby-board
sudo -u openlobby python3 setup.py
sudo reboot
```

See [DEPLOY.md](DEPLOY.md) for the full step-by-step instructions.

## Run without installing

```bash
python3 server.py
```

Open `http://localhost:2849/` for the display or `http://localhost:2849/staff` for the editor.

## What staff can update

- Welcome headline and subheadline
- Hero and background images
- Dining feature and hours
- Menu QR destination and label
- Guest Wi-Fi QR
- Guest notices
- Local highlights
- Important-information banner
- Section visibility and rotation timing
- Board name, calendar feed, timezone, and weather location

## Live feeds

- **Weather:** Open-Meteo; no API key or account
- **Calendar:** an optional ICS feed URL

The feeds are fetched by the Raspberry Pi and cached locally. If a feed is unavailable, the board falls back to its cache or a calm empty state.

## Data and backups

Runtime state is stored in `data/` and excluded from Git:

- `published.json` — content currently displayed
- `draft.json` — in-progress edits
- `backup.json` — previous published version
- `config.json` — password hash, calendar URL, timezone, weather location, and board name
- weather and calendar cache files

The published content can contain a guest Wi-Fi password, and `config.json` can contain a private calendar URL. Treat backups as sensitive:

```bash
deploy/backup.sh /media/usb
```

## Technology

- Python 3 standard library
- Vanilla JavaScript and CSS
- Local JSON storage
- Bundled QR generator
- Chromium kiosk mode
- No npm, database, hosted backend, telemetry, or application subscription

## Licence and bundled assets

Project code and bundled example photographs are distributed under the [MIT License](LICENSE). Copyright © 2026 Greg Weir and Tartanleaf.com Inc.

The bundled Inter and Cormorant fonts use the SIL Open Font License 1.1. The QR generator uses the MIT License. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Support and contributions

This repository is published for people who find it useful. Issues and pull requests may be opened, but there is no guaranteed response time, individual deployment help, security maintenance, or roadmap. See [CONTRIBUTING.md](CONTRIBUTING.md).
