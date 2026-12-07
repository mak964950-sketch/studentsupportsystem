# Data-flow diagram and trust boundaries

```mermaid
flowchart LR
  subgraph TB1[TB1: User devices and external network]
    S[Student]
    W[Staff]
    A[Administrator]
  end
  subgraph TB2[TB2: University web application boundary]
    HTTPS[HTTPS ingress / reverse proxy]
    BrowserForm[Flask form validation and CSRF]
    RBAC[Authentication and role/record authorization]
    Workflow[Case workflow services]
    FileCheck[Upload allow-list, size and signature checks]
  end
  subgraph TB3[TB3: Private data boundary]
    Main[(Application DB: profile, cases, messages, metadata)]
    Audit[(Audit DB: security and activity events)]
    Upload[(Private upload directory)]
    Keys[Secrets: signing and Fernet keys]
  end
  S -->|credentials, case text, documents| HTTPS
  W -->|credentials, replies, notes, updates| HTTPS
  A -->|credentials, assignments, admin actions| HTTPS
  HTTPS --> BrowserForm --> RBAC --> Workflow
  Workflow -->|encrypted sensitive columns| Main
  Workflow -->|minimal event metadata| Audit
  Workflow --> FileCheck -->|random storage key| Upload
  Keys --> RBAC
  Keys --> Workflow
  Main -->|case data after authorization| HTTPS
  Upload -->|attachment after authorization| HTTPS
  Audit -->|admin-only filtered history| HTTPS
```

## Trust boundaries

- **TB1 to TB2:** Untrusted clients and network. Use TLS at the ingress, CSRF tokens, server-side validation, authentication, secure cookies, and rate limits.
- **TB2 to TB3:** Privileged application access to persistent data. Enforce record scope before reads/writes, encrypt selected values, use ORM binding, restrict file paths, protect keys, and back up both databases.
- **Audit boundary:** Admins may read audit metadata. Application code must avoid adding passwords, message bodies, free-form descriptions, uploaded bytes, or failed-login email addresses to event details.
- **External asset boundary:** Bootstrap is loaded from a CDN in this implementation. A production deployment can vendor and self-host assets to reduce this dependency.
