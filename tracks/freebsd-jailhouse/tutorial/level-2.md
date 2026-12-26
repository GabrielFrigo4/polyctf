# Nivel 2 — Delegacao ZFS & Snapshots

## Objetivo

Descobrir configuracoes sensiveis retidas em snapshots antigos mesmo apos redacao no estado atual (`head`).

## Fluxo

```mermaid
flowchart LR
    A["GET /api/zfs/read"] --> B{"snap?"}
    B -- "head" --> C["service_config=redacted"]
    B -- "pre-rotate" --> D["Expoe flag2.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8301/api/zfs/read?dataset=zroot/jails/edgeweb&snap=head"
```

## Mitigacao

Rotacione credenciais comprometidas e destrua snapshots que contenham segredos antigos.
