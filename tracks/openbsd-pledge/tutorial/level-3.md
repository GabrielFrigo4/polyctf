# Nivel 3 — Politica doas & Ancoras pf

## Objetivo

Identificar regras `permit` amplas sem restricao de `args` em `/etc/doas.conf` com modo `0600`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/doas/check"] --> B{"mode == 0600?"}
    B -- "Nao" --> C["403 insecure_doas_conf_mode"]
    B -- "Sim" --> D{"user possui args vazios?"}
    D -- "auditor" --> E["Libera flag3.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8302/api/doas/check?user=auditor&mode=0600"
```

## Mitigacao

Defina sempre `args` explicitos em `/etc/doas.conf`, mantenha permissao `0600` e valide com `doas -C`.
