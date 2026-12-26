# Walkthrough — WireGuard Pivot Nivel 1

```mermaid
flowchart LR
    A[wg0.conf] --> B[peer-audit-netbsd-01]
    B --> C[/api/tunnel/status]
    C --> D[Flag L1]
```

```sh
curl "http://127.0.0.1:8550/api/tunnel/status?peer=peer-audit-netbsd-01"
```
