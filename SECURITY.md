# Security policy

This is an independently developed SDK; production validation remains pending. Do not use it in production until the release gates and your independent compliance review pass.

- Never post Client IDs, secrets, real invoices, QR data, or signed invoice payloads in public issues.
- Keep secrets in server-side secret storage. The live transport restricts the URL, verifies TLS, disables redirects and never automatically retries.
- Simulation is in-process (PHP) or loopback-only (Python). Treat simulated responses as untrusted test data, never as real fiscal records.
- Use GitHub private vulnerability reporting if enabled after repository creation. Otherwise contact the maintainer privately through their verified profile. Provide a minimal synthetic reproduction only.
- Rotate exposed credentials immediately through the JoFotara portal. Do not serialize credential or client objects or log raw requests/responses.
- Keep invoice and response retention encrypted with tenant-specific access control.

## Reporting and response
Use the repository's **Security → Report a vulnerability** flow once private reporting is enabled. If disabled, contact the maintainer privately before sharing any details. Do not publicly post exploit details, credentials or actual taxpayer records. Include affected version, minimal synthetic reproduction and impact. We aim to acknowledge within 48 hours and coordinate a fix and disclosure; no guaranteed response SLA.

See [security assurance and threat model](docs/SECURITY-ROADMAP.md) for controls, evidence and outstanding manual release gates.
