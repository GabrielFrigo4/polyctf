# Nivel 2 — Integridade com Veriexec

## Objetivo

Detectar divergencia de digest SHA-256 em artefatos monitorados pelo banco Veriexec em `/api/veriexec/check`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/veriexec/check"] --> B{"expected == observed?"}
    B -- "Sim (sensor)" --> C["tampered=false"]
    B -- "Nao (helper)" --> D["tampered=true + flag2.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8303/api/veriexec/check?binary=/usr/local/bin/helper"
```

## Mitigacao

Mantenha `/etc/signatures` atualizado e configure `veriexecctl` com `strict >= 2` em producao.
