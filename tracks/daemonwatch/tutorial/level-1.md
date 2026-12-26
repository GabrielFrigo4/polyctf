# Tutorial — Nível 1: Unidade Superprivilegiada (DaemonWatch)

O painel `/api/units` expõe o inventário de serviços Unix e suas permissões de arquivo de configuração.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[GET /api/units?unit=nginx] --> B[Unidade hardened 0640]
    B --> C[Enumerar unidade telemetry-agent]
    C --> D[Identificar root + 0644]
    D --> E[Capturar audit_receipt.txt]
```

## Passo a Passo

1. Consulte o serviço padrão `nginx` (sem vazamento):

```sh
curl -s "http://127.0.0.1:8094/api/units?unit=nginx"
```

2. Audite a unidade `telemetry-agent` executando como `root` com configuração `0644`:

```sh
curl -s "http://127.0.0.1:8094/api/units?unit=telemetry-agent"
```
