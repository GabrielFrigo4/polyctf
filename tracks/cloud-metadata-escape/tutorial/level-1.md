# Walkthrough — Cloud Metadata Nivel 1

```mermaid
flowchart LR
    A[imds_policy.json] --> B[X-Metadata-Token]
    B --> C[/latest/meta-data/role]
    C --> D[Flag L1]
```

```sh
curl -H "X-Metadata-Token: imds-v2-audit-session" http://127.0.0.1:8540/latest/meta-data/role
```
