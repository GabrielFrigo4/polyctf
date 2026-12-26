# Nivel 3 — Capsicum Capability Mode

## Objetivo

Acessar `flag3.txt` respeitando o modo capability do FreeBSD Capsicum (`openat` relativo ao `dirfd` com direitos minimos).

## Fluxo

```mermaid
flowchart LR
    A["GET /api/capsicum/open"] --> B{"mode == openat?"}
    B -- "Nao" --> C["403 ECAPMODE"]
    B -- "Sim" --> D{"rights == CAP_READ,CAP_LOOKUP?"}
    D -- "Sim" --> E["Libera flag3.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8301/api/capsicum/open?mode=openat&rights=CAP_READ,CAP_LOOKUP&target=flag3.txt"
```

## Mitigacao

Chame `cap_enter(2)` apos abrir descritores e reduza direitos com `cap_rights_limit(2)`.
