# Nivel 3 — Linux Capabilities & Superficie Minima

## Objetivo

Calcular o conjunto minimo de capabilities POSIX necessario para o daemon operar sem privilegios excessivos.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/caps/audit?caps=..."] --> B["Calcula bitmask"]
    B --> C{"Somente CAP_NET_BIND_SERVICE?"}
    C -- "Nao" --> D["403 excessive_or_wrong_capabilities"]
    C -- "Sim" --> E["Libera flag3.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8306/api/caps/audit?caps=CAP_NET_BIND_SERVICE"
```

## Mitigacao

Utilize `CapabilityBoundingSet=` e `AmbientCapabilities=` com o menor conjunto funcional no unit file systemd.
