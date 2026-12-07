# System design

## Architecture

The system uses a Flask application factory and four route groups: authentication, student, staff, and administrator. Route handlers validate forms and call application services. SQLAlchemy models represent users, student profiles, support cases, categories, messages, and attachment metadata. A separate SQLAlchemy bind stores audit events in a second SQLite file. Jinja templates render server-side pages with Bootstrap and local responsive styles.

## Data model

- `User` stores email, name, password hash, role, and active state. A user can have a student profile, cases, staff assignments, and messages.
- `StudentProfile` stores unique student number, encrypted course and phone, and year of study.
- `Category` provides six seeded support areas and may be added or hidden by an administrator.
- `Case` belongs to a student and category, may be assigned to one staff member, and has constrained status and priority values. A public opaque case code is used in URLs; authorization still checks the database owner/assignee.
- `Message` belongs to a case and author; `visibility` is either `public` or `internal`. Its body is encrypted.
- `Attachment` stores metadata and a random storage key. The file itself lives under `instance/uploads`, not under `static`.
- `AuditEvent` belongs to the audit database and records actor snapshot, action, entity, safe structured details, event kind, and timestamp. It does not contain case text or credentials.

## Data flow and transaction behavior

1. A student submits a validated form. The route creates a case, verifies any files, writes random-named files to private storage, stores metadata, queues an audit event, and commits.
2. A staff/admin query is always scoped by role. Students are filtered by `student_id`; staff are filtered by `assigned_staff_id`; admin routes require the admin role.
3. Student conversation queries include only public messages. Staff and admin detail views may include internal messages.
4. Audit events use a second SQLite engine. A session commit coordinates both connections in-process but is not a durable distributed transaction. Operational monitoring must detect partial failure; production should consider a transactional outbox or a database architecture with stronger coordination.
5. Downloads resolve a storage identifier below the private upload root, check relationship-based authorization, and send the bytes as an attachment with an octet-stream content type.

## Validation and state

WTForms handles bounded input and CSRF tokens. The database enforces key relationships, uniqueness, status/priority and visibility check constraints, and query indexes. A student reply to an awaiting case moves it to in-progress. A closed case can be reopened by its owner. Staff can request information, which creates a student-visible message and marks the case as awaiting student. Administrators assign active staff and may change status and priority.
