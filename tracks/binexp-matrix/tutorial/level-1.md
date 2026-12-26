# Nivel 1 — B1: Pilha, Canary & RETGUARD

## Objetivo

Compreender como uma validacao de tamanho baseada no tamanho total da `struct` (em vez do tamanho do campo destino) permite sobrescrever um campo adjacente na pilha mesmo com protecoes de retorno (`stack canary` / `RETGUARD`) ativas.

## Fluxo do Laboratorio

```mermaid
flowchart LR
    A["Entrada HTTP (/api/b1?input=...)"] --> B["Binario C11 b1_stack"]
    B --> C{"n <= sizeof(frame)?"}
    C -- "n > 36" --> D["Rejeitado"]
    C -- "n <= 32" --> E["privilege permanece 0"]
    C -- "33..36 bytes" --> F["Sobrescreve frame.privilege"]
    F --> G["Libera flag1.txt"]
```

## Analise

Em `src/b1_stack.c`, a estrutura `auth_frame` agrupa `ticket[32]` e `privilege` de forma contigua. A copia compara `n` contra `sizeof(frame)`, permitindo alterar `privilege` sem tocar no endereco de retorno.

```sh
cc -std=c11 -O1 -Wall -Wextra -o /tmp/b1_stack tracks/binexp-matrix/src/b1_stack.c
POLYCTF_FLAG_DIR=/tmp/flags /tmp/b1_stack "guest"
```

## Mitigacao

Valide sempre o comprimento contra `sizeof(frame.ticket) - 1` e utilize `memcpy` com limite explicito do campo de destino.
