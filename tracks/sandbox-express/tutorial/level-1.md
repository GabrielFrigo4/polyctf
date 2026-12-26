# Tutorial — Nível 1: Sinal de Bancada (Sandbox Express)

Este desafio rápido valida todo o fluxo de requisição HTTP e captura de flag em cabeçalho de resposta.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[GET / em 127.0.0.1:8099] --> B[Sem cabeçalho de flag]
    B --> C[GET /health]
    C --> D[Ler X-Sandbox-Flag]
    D --> E[Submeter flag1.txt]
```

## Passo a Passo

1. Inspecione os cabeçalhos da rota `/health`:

```sh
curl -i http://127.0.0.1:8099/health
```

2. Copie o valor de `X-Sandbox-Flag` e submeta no PolyCTF.
