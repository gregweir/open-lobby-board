# Security and deployment assumptions

Open Lobby Board is a small local information display, not an Internet-facing service or security product.

## Intended threat model

The Raspberry Pi, lobby display, and staff devices are expected to share a trusted, non-routable local subnet. Port `2849` must not be forwarded or exposed to the public Internet.

The application uses HTTP, one shared staff password, and in-memory login tokens. It does not provide TLS, individual accounts, multifactor authentication, audit logging, centralized revocation, intrusion detection, or guaranteed security updates.

## Published information

The following endpoints are intentionally available to devices that can reach the Pi:

- lobby content;
- weather and calendar display results;
- basic health information;
- a configured guest Wi-Fi QR payload.

The Wi-Fi QR contains the guest network password when one is configured. Use only credentials intended for guests. Never enter a staff, management, payment, lock, camera, building-control, or operations-network credential.

## Staff editor

`/staff` is password-protected, but the password and session token travel over local HTTP. Network isolation is therefore part of the security boundary.

Use a strong, unique staff-editor password. Do not reuse a password from any other hotel system. If the subnet includes untrusted clients, add appropriate segmentation, firewall rules, or an authenticated TLS reverse proxy maintained by someone qualified to operate it.

## Data handling

Do not store:

- guest names or contact information;
- booking or payment information;
- door, alarm, or lock codes;
- staff credentials;
- private operational instructions;
- information needed for an emergency response.

Runtime JSON files and backups can contain a password hash, a guest Wi-Fi password, and a private calendar URL. Protect backups and remove them before sharing a system image or support archive.

## Vulnerability reports

Avoid posting credentials, private calendar URLs, or working exploit details in a public issue. A private GitHub security advisory is preferred when that facility is available.

This project is maintained on a best-effort basis. Reports may be reviewed, but acknowledgement, remediation, release timing, and long-term security support are not guaranteed.
