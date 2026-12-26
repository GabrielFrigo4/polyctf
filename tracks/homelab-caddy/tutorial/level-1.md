# Walkthrough — HomeLab Caddy Nivel 1

```mermaid
flowchart LR
    A[Cliente] --> B[Caddyfile]
    B --> C[/internal/status]
    C --> D[Flag L1]
```

```sh
curl -H "X-Forwarded-Host: lab-admin.internal" http://127.0.0.1:8520/internal/status
```
