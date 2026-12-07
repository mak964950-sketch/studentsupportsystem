# Security controls and mitigation mapping

| Control | Implementation | Addresses | Evidence |
| --- | --- | --- | --- |
| Password protection | Werkzeug `scrypt` password hash; no password serialization. | Spoofing, disclosure | `tests/test_auth.py` |
| Authentication throttling | Flask-Limiter on login and registration POST; configurable storage URI. | Spoofing, denial of service | Route decorators; configure shared backend in deployment. |
| Server-side RBAC | Role decorators plus owner/assignee filtering. | IDOR, elevation of privilege | `tests/test_permissions.py` |
| CSRF | Flask-WTF global protection and hidden tokens in mutating forms. | Tampering, session riding | `tests/test_security.py` |
| At-rest encryption | Fernet SQLAlchemy type for case description, message body, course, and phone. | Information disclosure | Raw database ciphertext assertion in `tests/test_cases.py` |
| SQL safety and output encoding | SQLAlchemy expressions/bound values and Jinja autoescape. | Tampering, XSS | Application routes and templates; include manual payload review. |
| Secure session baseline | HttpOnly, SameSite=Lax, 30-minute lifetime; Secure cookies in production. | Spoofing, disclosure | `app/config.py`; production deployment requires HTTPS. |
| Response headers | CSP, frame denial, nosniff, referrer and permissions policies. | XSS, clickjacking, disclosure | `tests/test_security.py` |
| Private document handling | Allow-listed extensions, content signatures, size caps, random file names, storage outside static, authorization on downloads. | Disclosure, tampering, denial of service | `tests/test_cases.py` |
| Audit separation | Separate SQLite bind, indexed event data, safe-detail allow-list. | Repudiation, detection | `tests/test_auth.py`, `tests/test_cases.py` |
| Production secrets | Startup requires explicit signing and Fernet keys when `APP_ENV=production`. | Spoofing, disclosure | `tests/test_security.py` |
| Database structure | Unique constraints, foreign keys, check constraints, indexes, explicit migration versions. | Tampering, integrity | `app/models/`, `migrations/` |

## Operations required outside the code

Use TLS, a secret manager, restrictive file/database permissions, shared rate-limit storage, routine patching, encrypted backups, recovery drills, log monitoring, retention controls, incident response, malware scanning, accessibility review, and institutional identity/MFA where required.
