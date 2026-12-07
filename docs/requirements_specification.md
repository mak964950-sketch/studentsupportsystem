# Requirements specification

## Purpose and scope

Northbridge University Student Support is a single web portal for handling non-emergency support requests. It gives students a private way to describe an issue, attach supporting documents, and communicate with authorised staff. Staff process cases assigned to them. Administrators manage accounts, categories, workload, and audit history.

The portal is not an emergency service, clinical record system, student information system, or identity provider. Deployments must publish support hours and escalation routes appropriate to their institution.

## Functional requirements

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| FR-01 | Students can register, sign in, and update course/contact profile data. | Registration, login, profile tests. |
| FR-02 | Students can submit a case in one of six default categories and attach up to three supporting documents. | Case creation and upload tests. |
| FR-03 | Students can view and reply to their own non-closed cases and reopen a closed case. | Ownership and workflow tests. |
| FR-04 | Staff can view only assigned cases, update status and priority, communicate publicly, request information, and add private notes. | Staff scope, status, and privacy tests. |
| FR-05 | Administrators can view cases, assign active staff, manage people and categories, and inspect reports and audit events. | Admin route/workflow tests and UI. |
| FR-06 | All roles can see a case activity timeline appropriate to their role. | Audit-backed timeline views. |
| FR-07 | Case lists support text search, filters, and pagination. | Student, staff, and admin list routes. |
| FR-08 | Dashboards display counts from current database records. | Dashboard queries and rendered chart values. |

## Security requirements

| ID | Requirement |
| --- | --- |
| SR-01 | Passwords must use a password hashing function and must never be stored in plain text. |
| SR-02 | Every protected action must enforce role and record ownership/assignment on the server. |
| SR-03 | Students must never read another student's case or private internal staff note. |
| SR-04 | All state-changing browser forms must use CSRF protection. |
| SR-05 | Sensitive profile and case-conversation fields must be encrypted at rest with a key supplied outside source control. |
| SR-06 | Uploads must be bounded, allow-listed, checked against file signatures where applicable, and stored outside the public web directory. |
| SR-07 | Authentication attempts must be rate limited and important security and administrative activity audited without recording credentials or free-form case content. |
| SR-08 | Production must require explicit signing/encryption secrets and use secure session cookies. |
| SR-09 | SQL must use ORM-bound values; output must use template escaping. |

## Ethical, privacy, and accessibility requirements

- Collect only identity and case information needed to route and resolve requests. Avoid asking for passwords or unrelated sensitive information.
- Explain who can see a case, how documents are used, expected response times, retention, and escalation routes before deployment.
- Do not infer wellbeing, disability, finances, or academic performance from case text for automated decisions. Prioritisation remains a human staff/admin decision.
- Provide keyboard-operable controls, visible labels, responsive layouts, and clear validation messages. Test with assistive technologies before institutional use.
- Establish retention, deletion, subject-access, safeguarding, and breach-response procedures with university data-protection stakeholders.

## Constraints and assumptions

SQLite is suitable for local demonstration and low-volume single-instance deployments. Multi-worker, high-volume, or highly available operation should use a managed relational database and shared rate-limit storage. Categories are seeded by migration and may be added or hidden by admins. Students self-register; staff accounts are provisioned by admins.
