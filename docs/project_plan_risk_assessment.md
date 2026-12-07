# Project plan and risk assessment

## Delivery stages

| Stage | Work | Review gate |
| --- | --- | --- |
| 1. Discovery | Define users, cases, six categories, status lifecycle, sensitive data, and escalation needs. | Stakeholder and requirements review. |
| 2. Design | Threat model, role matrix, separate data stores, encrypted fields, upload boundary, and UI flows. | Security and privacy design review. |
| 3. Build | Implement Flask factory, models, migrations, authentication, role-scoped workflows, private storage, audit service, and responsive views. | Code review against requirements and STRIDE mitigations. |
| 4. Verify | Run unit/integration tests, inspect route access, validate files and CSRF, and perform manual usability/accessibility checks. | Resolve defects and document actual test output. |
| 5. Deploy | Configure secrets, shared rate limit storage, TLS/reverse proxy, backups, retention, monitoring, and support procedures. | Operational and data-protection sign-off. |
| 6. Evaluate | Review tests, usability, residual risk, incidents, and stakeholder feedback; plan improvements. | Document acceptance and follow-up work. |

## Risk register

| Risk | Likelihood / impact | Mitigation and owner | Residual concern |
| --- | --- | --- | --- |
| Student views a case they do not own | Medium / High | Role decorators plus owner-scoped queries; return 404; automated IDOR tests. Owner: engineering. | Manual security testing is still needed across every new route. |
| Internal note appears to a student | Medium / High | Separate `visibility` field, staff/admin-only query paths, filtered student timeline, regression test. Owner: engineering. | Template/API changes must preserve visibility conditions. |
| Signing/encryption key loss or exposure | Medium / High | Environment-provided keys, production startup guard, restricted secret store, encrypted backups. Owner: IT. | Fernet key rotation is not automated; loss prevents decryption. |
| Malicious upload or public file exposure | Medium / High | Allow-list, signatures, size limits, random names, storage outside static, authenticated download. Owner: engineering/IT. | Malware scanning and content disarm/reconstruction are not included. |
| Staff/admin account compromise | Medium / High | Hashed passwords, rate limits, CSRF, secure cookies, access audit and least privilege. Owner: IT/admin. | MFA and central identity are not implemented. |
| Audit/application records diverge | Low / Medium | Same SQLAlchemy session and separate audit store; monitor database health and back up together. Owner: IT. | SQLite files do not share an atomic distributed transaction. |
| In-memory limiter resets or varies across workers | Medium / Medium | Configure shared Redis-compatible storage in production. Owner: IT. | Local default is only for development. |
| Misleading dashboard aggregation | Low / Medium | Derive counts directly from records and label metric scope. Owner: product/admin. | No service-level targets or validated analytics definitions yet. |
| Sensitive details collected unnecessarily | Medium / High | Data-minimisation prompts and guidance; privacy review, retention policy, and staff training. Owner: privacy/stakeholders. | Free-form case text remains difficult to classify or moderate. |

## Decision gates

No real student data should be entered until privacy notice, retention/deletion, incident response, backup recovery, operational alerting, production infrastructure, and accessibility review are approved by the responsible university teams.
