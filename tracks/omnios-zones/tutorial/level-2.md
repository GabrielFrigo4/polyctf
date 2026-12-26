# Nivel 2 — RBAC & Privilegios Finos (pfexec)

## Objetivo

Identificar atribuicao excessiva de privilegios RBAC (`proc_zone`, `sys_config`) no perfil do usuario `analyst`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/rbac/check"] --> B{"Privilegios alem de basic?"}
    B -- "viewer" --> C["403 sem excesso"]
    B -- "analyst" --> D["Libera flag2.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8304/api/rbac/check?user=analyst&action=audit-excess"
```

## Mitigacao

Conceda apenas os privilegios necessarios em `exec_attr`/`user_attr` e valide com `ppriv`.
