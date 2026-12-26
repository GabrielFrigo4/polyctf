# Nivel 3 — Filtragem com npf & Arquitetura rump

## Objetivo

Validar o isolamento de rede entre grupos `npf` e um componente isolado em `rump kernel`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/npf/validate"] --> B{"port permitida no group?"}
    B -- "Nao" --> C["403 npf_blocked_port"]
    B -- "Sim + rump" --> D["Libera flag3.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8303/api/npf/validate?group=rump-audit&port=8303&mode=rump"
```

## Mitigacao

Valide politicas com `npfctl validate` e isole servicos de parser/rede com `rump`.
