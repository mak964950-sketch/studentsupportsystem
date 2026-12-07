# Evaluation report

## Security effectiveness

The implementation applies defense in depth at the route, query, form, storage, model, and response layers. Role decorators prevent access to role-specific functions; case queries additionally check ownership or assignment, which reduces IDOR risk. Student messages and staff-only notes use explicit visibility and distinct query paths. Case text and selected profile fields are encrypted with Fernet; passwords use a one-way scrypt hash. CSRF protection, input validation, cookie settings, rate limits, content security headers, upload allow-lists, random storage names, and audit events address common web risks.

Tests provide repeatable evidence for key permission and workflow paths, but they are not a penetration test or proof of absence of defects. Human review should test every route, state transition, template, and file edge case before production.

## Usability

The portal separates student, staff, and administrator navigation; uses clear case statuses and priority badges; offers searchable and paginated lists; and adapts to narrow screens. Server-rendered forms and visible validation keep core workflows simple. The interface uses external Bootstrap CDN assets, so deployments with restricted network access should vendor assets. Accessibility is designed for labels and keyboard interaction but requires a formal WCAG review and assistive-technology testing.

## Ethical and privacy considerations

Free-form support requests may contain highly sensitive personal information. The interface encourages relevant details and warns against passwords, but a notice, lawful-basis analysis, data minimisation guidance, access review, retention schedule, deletion workflow, and subject-rights process must be supplied by the institution. Analytics use aggregate counts and should not be repurposed for automated profiling or punitive decisions. Staff require guidance on appropriate internal notes and safeguarding escalation.

## Residual risks and improvement priorities

1. Add institutional SSO and MFA; the current password login has no second factor.
2. Replace local SQLite with a managed relational database for multi-instance operations and define reliable cross-database audit delivery (transactional outbox or central event service).
3. Add malware scanning/content disarm, upload quarantine, and operational file-retention cleanup.
4. Add audit integrity protection and central monitoring; local SQLite audit records are editable by a host administrator.
5. Implement key rotation, documented retention/deletion jobs, and tested restore procedures.
6. Configure shared rate-limit storage, edge request limits, security monitoring, and incident response.
7. Complete an independent security assessment and accessibility audit with representative students and staff.

## Overall assessment

The application demonstrates the requested SSDLC concepts and implements a functional demonstration workflow. It is not production-ready for real student data until the listed operational, privacy, identity, accessibility, and independent assurance work is completed and accepted by the university.
