# Nivel 3 — Podman Rootless & User Namespaces

## Objetivo

Validar o calculo de mapeamento `subuid` e a rotulagem privada `:Z` para volumes de containers Podman rootless.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/podman/subuid"] --> B{"start >= 100000?"}
    B -- "Sim" --> C{"label == :Z?"}
    C -- "Nao" --> D["403 label privado obrigatorio"]
    C -- "Sim" --> E["host_uid + flag3.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8305/api/podman/subuid?start=100000&uid=1000&label=:Z"
```

## Mitigacao

Utilize `:Z` para volumes exclusivos de um container e valide mapeamentos com `podman unshare`.
