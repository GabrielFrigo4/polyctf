# Walkthrough — HomeLab Caddy Nivel 2

```mermaid
flowchart LR
    A[Caddyfile] --> B[metrics_key]
    B --> C[/api/metrics]
    C --> D[Flag L2]
```

```sh
curl "http://127.0.0.1:8520/api/metrics?key=caddy-ops-metrics"
```
