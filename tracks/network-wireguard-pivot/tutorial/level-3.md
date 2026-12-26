# Walkthrough — WireGuard Pivot Nivel 3

```mermaid
flowchart LR
    A[wg0.conf] --> B[10.42.0.0/24]
    B --> C[/api/route/inspect]
    C --> D[Flag L3]
```

```sh
curl "http://127.0.0.1:8550/api/route/inspect?subnet=10.42.0.0/24"
```
