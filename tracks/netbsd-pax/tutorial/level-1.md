# Nivel 1 — Controles PaX (MPROTECT, ASLR, Segvguard)

## Objetivo

Validar a combinacao endurecida de flags `paxctl` (`+M+A+G`) com operacao de memoria `rx` em `/api/pax/eval`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/pax/eval"] --> B{"+M +A +G ativos?"}
    B -- "Nao" --> C["403 pax_policy_incomplete"]
    B -- "Sim + op=rx" --> D["Libera flag1.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8303/api/pax/eval?flags=%2BM%2BA%2BG&op=rx"
```

## Mitigacao

Mantenha `security.pax.mprotect.enabled=1`, `security.pax.aslr.enabled=1` e `security.pax.segvguard.enabled=1`.
