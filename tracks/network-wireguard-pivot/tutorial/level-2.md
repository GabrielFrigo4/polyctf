# Walkthrough — WireGuard Pivot Nivel 2

```mermaid
flowchart LR
    A[pf.conf] --> B[X-Transit-Iface: wg0]
    B --> C[/api/firewall/check]
    C --> D[Flag L2]
```

```sh
curl -H "X-Transit-Iface: wg0" http://127.0.0.1:8550/api/firewall/check
```
