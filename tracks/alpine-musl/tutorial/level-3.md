# Nivel 3 — Runtime musl libc & mallocng

## Objetivo

Demonstrar um _integer multiplication overflow_ em 32 bits antes da verificacao de limite de alocacao em `/api/musl/check`.

## Fluxo

```mermaid
flowchart LR
    A["count * size"] --> B["Truncado para uint32"]
    B --> C{"wrapped < 4096 e exact >= 2^32?"}
    C -- "Nao" --> D["403 sem overflow"]
    C -- "Sim" --> E["Libera flag3.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8307/api/musl/check?count=16&size=32"
```

## Mitigacao

Utilize `ckd_mul()` (C23) ou `calloc(count, size)` com verificacao explicita de overflow antes de alocar buffers.
