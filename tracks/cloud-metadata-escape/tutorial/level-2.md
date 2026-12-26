# Walkthrough — Cloud Metadata Nivel 2

```mermaid
flowchart LR
    A[bucket_policy.json] --> B[key + object]
    B --> C[/api/bucket/object]
    C --> D[Flag L2]
```

```sh
curl "http://127.0.0.1:8540/api/bucket/object?key=readonly-bucket-audit&object=audit/policy.json"
```
