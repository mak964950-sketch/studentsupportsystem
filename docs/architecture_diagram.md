# Architecture diagram

```mermaid
flowchart LR
  Student[Student browser]
  Staff[Support staff browser]
  Admin[Administrator browser]
  CDN[Bootstrap CDN]
  subgraph AppBoundary[Application trust boundary]
    Proxy[HTTPS reverse proxy in deployment]
    Flask[Flask app and Blueprints]
    Auth[Login, CSRF, RBAC, rate limits]
    Services[Case, audit, migration and upload services]
    Models[SQLAlchemy ORM]
  end
  subgraph DataBoundary[Private data boundary]
    AppDB[(application.db)]
    AuditDB[(audit.db)]
    Files[(instance/uploads)]
    Secrets[Secret and Fernet keys]
  end
  Student -->|HTTPS| Proxy
  Staff -->|HTTPS| Proxy
  Admin -->|HTTPS| Proxy
  Proxy --> Flask
  Flask --> Auth
  Flask --> Services
  Services --> Models
  Models --> AppDB
  Services --> AuditDB
  Services --> Files
  Secrets --> Flask
  Student -. assets .-> CDN
  Staff -. assets .-> CDN
  Admin -. assets .-> CDN
```

The production reverse proxy, secret manager, monitoring, and backup services are deployment responsibilities. The local development server does not provide TLS or production-grade secret management.
