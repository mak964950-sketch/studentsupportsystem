# Deployment guide

## Local demonstration

Follow the README installation instructions, set `.env`, run `flask --app wsgi upgrade-db`, create an administrator with `flask --app wsgi create-admin`, and start the Flask development server. The development server and development key fallback are not production deployment settings.

## Production checklist

1. Use a supported Python runtime and install pinned/reviewed dependencies in an isolated environment.
2. Set `APP_ENV=production`, a random long `SECRET_KEY`, and a unique Fernet key in a secret manager. Do not put secrets in Git or shell history.
3. Configure a TLS-terminating reverse proxy and run Flask behind a production WSGI server. Set trusted proxy handling deliberately; do not trust client-supplied forwarding headers by default.
4. Set `RATELIMIT_STORAGE_URI` to a shared production backend. The default in-memory storage is development-only and does not coordinate multiple workers.
5. Apply `flask --app wsgi upgrade-db` as a controlled deployment step. Create the first administrator through the interactive CLI. Provision named staff accounts through the admin interface.
6. Restrict read/write access to the application database, audit database, upload directory, secret manager, and backups. Keep `instance/` outside the served static root.
7. Back up `application.db`, `audit.db`, uploads, and encryption/signing key material under separate access controls. Test a restore, including decryption, before launch.
8. Establish retention/deletion and access-review schedules. Monitor error rates, authentication throttles, storage capacity, database health, and suspicious access. Avoid logging form bodies and credentials.
9. Review privacy notices, lawful basis, safeguarding/escalation, breach notification, accessibility, and support operating hours with the appropriate university teams.
10. Consider self-hosting Bootstrap, a managed SQL database, central append-only audit logging, malware scanning, MFA/SSO, and an outbox for reliable cross-store audit delivery.

## Key rotation and restore

Current Fernet values cannot be read without the matching key. Before rotation, backup both databases, plan a re-encryption migration that reads with the old key and writes with the new one, validate counts, then securely retire the old key only after recovery tests. A missing key cannot be reconstructed from the database.
