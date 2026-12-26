# Walkthrough — Cloud Metadata Nivel 3

```mermaid
flowchart LR
    A[imds_policy.json] --> B[X-Socket-Scope]
    B --> C[/api/container/inspect]
    C --> D[Flag L3]
```

```sh
curl -H "X-Socket-Scope: container-inspect-ro" http://127.0.0.1:8540/api/container/inspect
```
