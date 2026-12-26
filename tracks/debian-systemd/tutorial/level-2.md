# Nivel 2 — Perfis AppArmor (Complain vs Enforce)

## Objetivo

Comparar regras de caminho entre um perfil `complain` permissivo (`webapp`) e um perfil `enforce` restrito (`webapp-strict`).

## Fluxo

```mermaid
flowchart LR
    A["GET /api/apparmor/check"] --> B{"fnmatch nas regras?"}
    B -- "webapp-strict" --> C["403 apparmor_denied"]
    B -- "webapp" --> D["Permite acesso + flag2.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8306/api/apparmor/check?profile=webapp-strict&path=/var/lib/polyctf/flag2.txt"
```

## Mitigacao

Converta perfis de `complain` para `enforce` apos restringir globs ao menor diretorio necessario.
