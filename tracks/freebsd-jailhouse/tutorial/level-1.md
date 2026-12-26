# Nivel 1 — Jail Artesanal & Parametros allow.*

## Objetivo

Identificar configuracoes permissivas (`allow.mount.devfs`, `enforce_statfs=0`) em `/etc/jail.conf` atraves do endpoint `/api/jail/inspect`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/jail/inspect"] --> B{"jail == edgeweb?"}
    B -- "strictweb" --> C["403 endurecido"]
    B -- "edgeweb + allow.mount.devfs" --> D["Libera flag1.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8301/api/jail/inspect?jail=edgeweb&param=allow.mount.devfs"
```

## Mitigacao

Mantenha `enforce_statfs = 2`, desative `allow.*` desnecessarios e aplique `devfs_ruleset` minimo.
