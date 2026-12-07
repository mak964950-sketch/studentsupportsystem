# STRIDE threat model

| Threat | Example in this system | Existing controls | Residual risk / next action |
| --- | --- | --- | --- |
| Spoofing | Attacker guesses or reuses a student/staff password. | Werkzeug scrypt hashes, generic login response, per-route rate limits, session cookies with HttpOnly and SameSite. | MFA and institutional SSO are absent; add them for production. |
| Tampering | Student changes a case ID, status, category, or assignment in a request. | Server-side role checks, owner/assignee scoped queries, WTForms choices, database constraints, CSRF protection. | Test every new endpoint and add concurrency/transition rules as workflow grows. |
| Repudiation | A user denies changing status or assignment. | Separate audit database captures actor, action, entity, event type, and timestamp. | SQLite audit records are not tamper-proof against host administrators; export to append-only central logging in production. |
| Information disclosure | Student reads another case, internal note, document, or error detail. | 404 for out-of-scope cases, public-only student message query, download ownership checks, private upload storage, generic auth errors, encrypted fields, CSP/security headers. | Add independent penetration testing, malware scanning, and operational response procedures. |
| Denial of service | Repeated login attempts or oversized files consume resources. | Login/register rate limits, 16 MB request cap, 8 MB per-file and three-file cap, pagination. | In-memory limits are not shared; configure Redis and edge limits in production. Add monitoring and queue limits. |
| Elevation of privilege | Student posts to admin route or staff accesses unassigned case. | `roles_required` on protected routes and relationship-scoped case lookup; admin-only assignment/user/category routes. | Review route map during each release and run automated plus manual authorization checks. |

## Assets and entry points

Assets include identities, student profile data, case text, messages, supporting documents, account access, assignments, and audit history. Entry points include registration/login, case forms, replies, status/assignment controls, account/category administration, search/filter query parameters, and attachment download routes.

## Assumptions

The deployment operator provides HTTPS, host hardening, backups, secret management, patching, alerting, and a privacy/retention policy. The application alone does not establish these operational controls.
