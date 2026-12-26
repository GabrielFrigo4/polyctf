# Tutorial — Nível 1: Reconhecimento de Superfície

Neste primeiro contato com o PolyCTF, você aprenderá a inspecionar cabeçalhos HTTP de resposta e capturar sua primeira flag dinâmica.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[Briefing & Dossiê] --> B[GET / em 127.0.0.1:8091]
    B --> C[Ler header X-Sandbox-Flag]
    C --> D[Submeter flag1.txt]
```

## Passo a Passo

1. Faça uma requisição HTTP exibindo os cabeçalhos de resposta:

```sh
curl -i http://127.0.0.1:8091/
```

2. Observe o cabeçalho customizado `X-Sandbox-Flag` na resposta `200 OK`.
3. Copie o valor no formato `POLYCTF{...}` e envie no campo de submissão do Nível 1.

> Rotas inexistentes como `/unknown` retornam `404 Not Found` sem vazar nenhuma flag.
