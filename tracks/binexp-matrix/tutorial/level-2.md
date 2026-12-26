# Nivel 2 — B2: Ciclo de Vida de Heap & Alocadores

## Objetivo

Observar o efeito de uma referencia obsoleta (_stale pointer_ / UAF) quando um slot liberado e reutilizado sem invalidar o ponteiro ativo.

## Fluxo do Laboratorio

```mermaid
flowchart LR
    A["alloc_guest"] --> B["active_ref aponta para pool"]
    B --> C["free_guest (nao zera active_ref)"]
    C --> D["reuse:<payload>"]
    D --> E["check avalia active_ref->role"]
    E -- "role == 1" --> F["Libera flag2.txt"]
```

## Verificacao

```sh
cc -std=c11 -O1 -Wall -Wextra -o /tmp/b2_heap tracks/binexp-matrix/src/b2_heap.c
POLYCTF_FLAG_DIR=/tmp/flags /tmp/b2_heap "alloc_guest,check"
```

## Mitigacao

Anule ponteiros imediatamente apos `free()` e prefira alocadores com metadados segregados e _guard pages_ (`otto malloc`, `mallocng`, `jemalloc`).
