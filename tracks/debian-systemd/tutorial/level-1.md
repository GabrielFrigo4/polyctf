# Nivel 1 — Hardening de Unidades systemd

## Objetivo

Localizar um _drop-in override_ (`backup.service.d/override.conf`) que remove protecoes de isolamento e expoe segredos via `Environment=`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/systemd/unit?name=..."] --> B{"Unit ou drop-in?"}
    B -- "backup.service" --> C["Endurecido (sem token)"]
    B -- "backup.service.d/override.conf" --> D["ProtectSystem=no + Environment"]
    D --> E["Vaza flag1.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8306/api/systemd/unit?name=backup.service"
```

## Mitigacao

Revise overrides em `/etc/systemd/system/*.d/` com `systemd-analyze security` e armazene segredos fora de diretivas `Environment=`.
