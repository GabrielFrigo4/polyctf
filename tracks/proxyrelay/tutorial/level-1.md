# Walkthrough — ProxyRelay Nivel 1

```mermaid
flowchart LR
    A[URL de upstream] --> B[urlparse canonico]
    B --> C{hostname == allowlist?}
    C -->|Nao| D[403 Forbidden]
    C -->|Sim| E[200 OK]
```

Sempre valide `scheme` e `hostname` exatos apos parsing canonico, nunca por `startswith()`.
