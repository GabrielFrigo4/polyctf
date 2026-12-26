# Walkthrough — FluaBridge Nivel 1

```mermaid
flowchart LR
    A[bridge.lua] --> B[X-Bridge-Token]
    B --> C[/api/config]
    C --> D[Flag L1]
```

## Passos

1. Inspecione `leaks/bridge.lua` na aba de Evidencias.
2. Envie uma requisicao local com o cabecalho esperado:

```sh
curl -H "X-Bridge-Token: flua-audit-readonly" http://127.0.0.1:8510/api/config
```

3. Em producao, evite tokens estaticos em codigo e restrinja o acesso por socket local ou permissao `0600`.
