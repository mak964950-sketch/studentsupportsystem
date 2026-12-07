# Test plan and actual results

## Test plan

| Area | Planned verification |
| --- | --- |
| Registration and login | Valid registration, normalized email, hashed password, successful sign-in, generic invalid-login response and security audit. |
| RBAC / IDOR | Student cannot open another student's case; staff cannot open unassigned work; student cannot access admin routes. |
| Cases and privacy | Create case, assert sensitive text is encrypted at rest, student reply moves awaiting case forward, internal note is not rendered to student. |
| CSRF | Missing token on state-changing login POST receives HTTP 400. |
| Validation and uploads | Weak password rejected; unsupported upload rejected; valid PDF stored privately and authorized download works. |
| Audit | Login, case creation, assignment, and safe metadata are persisted without message text. |
| Admin/staff workflows | Assign an active staff member, update status and priority, and complete the student reply workflow. |
| Integration | Exercise authentication, case creation, staff handling, student response, and final state. |

## Actual result

**Verified 2026-12-01:** `python -m pytest -q` — 17 passed, 0 failed, 0 skipped.

The run used Python 3.14.7 on Windows. The suite emits dependency deprecation warnings for WTForms choice tuples and SQLAlchemy's legacy `Query.get()` usage; these do not fail tests. Production database behavior, browser compatibility, CDN availability, and deployment infrastructure are not covered by this test run.
