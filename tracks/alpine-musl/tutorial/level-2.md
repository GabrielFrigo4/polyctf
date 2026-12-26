# Nivel 2 — Particularidades de ash/BusyBox & su-exec

## Objetivo

Garantir a reducao de privilegios portavel em Alpine Linux usando `su-exec` para usuario nao-root e flags compativeis com BusyBox `ash`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/ash/exec"] --> B{"wrapper == su-exec?"}
    B -- "Nao" --> C["403 unsafe_wrapper"]
    B -- "Sim" --> D{"user nao-root?"}
    D -- "Nao" --> E["403 must_drop_to_non_root"]
    D -- "Sim" --> F{"Sem flags GNU?"}
    F -- "Sim" --> G["Libera flag2.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8307/api/ash/exec?wrapper=su-exec&user=svcapp"
```

## Mitigacao

Em containers e hosts Alpine, prefira `su-exec <user>:<group>` com scripts POSIX estritos validados em `ash`.
