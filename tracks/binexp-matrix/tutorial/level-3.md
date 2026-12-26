# Nivel 3 — B3: Format Strings & Validacao de Limites

## Objetivo

Identificar como especificadores de formato controlados pelo usuario permitem inspecionar posicoes internas da tabela de diagnostico.

## Fluxo do Laboratorio

```mermaid
flowchart LR
    A["Entrada HTTP (/api/b3?fmt=...)"] --> B["Parser de formato em b3_format"]
    B --> C["Slot 1: polyctf-diag"]
    B --> D["Slot 2: 0x00001040"]
    B --> E["Slot 3: flag3.txt"]
    B --> F["Slot 4: audit-ok"]
```

## Verificacao

```sh
cc -std=c11 -O1 -Wall -Wextra -Wformat=2 -o /tmp/b3_format tracks/binexp-matrix/src/b3_format.c
POLYCTF_FLAG_DIR=/tmp/flags /tmp/b3_format "%1\$s"
```

## Mitigacao

Nunca passe entrada externa como string de formato; use sempre literais fixos (`printf("%s", input)`) e compile com `-Wformat=2`.
