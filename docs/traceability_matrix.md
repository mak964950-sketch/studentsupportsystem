# Requirements-to-threat-control-test traceability

| Requirement | Threats | Controls | Tests / evidence |
| --- | --- | --- | --- |
| FR-01 / SR-01: register and authenticate securely | Spoofing, disclosure | scrypt password hash, generic failures, rate limits, secure session settings | `test_student_registration_creates_hashed_account_and_profile`, `test_invalid_login_is_generic_and_audited`, `test_successful_login` |
| FR-02: submit categorized support request and documents | Tampering, disclosure, denial of service | WTForms validation, active category lookup, allow-listed signatures, file caps, private storage | `test_student_submits_case_and_sensitive_text_is_encrypted`, `test_file_upload_validates_extension_and_download_is_private` |
| FR-03 / SR-02: student tracks and replies only to own cases | IDOR, tampering | Owner-filtered case lookup, CSRF, workflow transition | `test_student_cannot_open_another_students_case`, `test_staff_updates_status_and_student_reply_completes_workflow` |
| FR-04 / SR-03: staff processes assigned cases and private notes | Elevation of privilege, disclosure | Assigned-staff filter, explicit message visibility, student public-only query | `test_staff_can_only_open_assigned_cases`, `test_internal_staff_note_is_hidden_from_student` |
| FR-05: admin manages assignment, accounts, categories, audit | Elevation of privilege, repudiation | Admin-only routes, active-staff validation, audit events | `test_admin_assignment_and_access_toggle`; route coverage in admin blueprint |
| FR-06 / SR-07: timeline and audit history | Repudiation, disclosure | Separate audit bind, safe metadata allow-list, internal visibility filtering | `test_invalid_login_is_generic_and_audited`, `test_case_id_and_notes_do_not_leak_in_admin_audit_details` |
| FR-07: search, filters, pagination | Denial of service, disclosure | Bounded query strings, SQLAlchemy binding, role-scoped base query, pagination | List route implementation; add boundary tests during extended verification |
| FR-08: dynamic dashboards | Tampering, privacy | Database-derived counts; aggregate metrics only | Dashboard route queries; browser/manual review recommended |
| SR-04: CSRF protection | Tampering / session riding | Flask-WTF global CSRF protection | `test_csrf_rejects_mutating_post_without_token` |
| SR-05: sensitive data at rest encrypted | Information disclosure | Fernet type decorator; key outside source | Ciphertext assertion in `test_student_submits_case_and_sensitive_text_is_encrypted` |
| SR-06: secure supporting documents | Disclosure, malicious content, denial of service | Private path resolution, signature and type checks, size limits, authorized downloads | Upload test; add malware scanning before production |
| SR-08: production secret/cookie configuration | Spoofing, disclosure | Startup rejects absent production secrets; secure cookies | `test_production_refuses_missing_encryption_secret`, `test_security_headers_and_secure_cookie_flags` |
| SR-09: injection and XSS safety | Tampering, information disclosure | ORM expressions and Jinja autoescaping | Code review and payload-based manual testing required |

`docs/test_plan_results.md` records the actual overall test execution separately. A listed test provides evidence only when it has been run successfully.
