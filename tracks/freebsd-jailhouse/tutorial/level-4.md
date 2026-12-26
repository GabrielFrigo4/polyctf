# Nivel 4 — pf/ipfw & rc.d Endurecido

## Objetivo

Validar a ordem de avaliacao `quick` e politica `default-deny` no firewall `pf`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/pf/audit"] --> B["block log all"]
    B --> C{"tcp/443 quick?"}
    C -- "tcp/22" --> D["403 block in quick"]
    C -- "tcp/443" --> E["pass + flag4.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8301/api/pf/audit?proto=tcp&port=443&policy=default-deny"
```

## Mitigacao

Valide regras com `pfctl -nf /etc/pf.conf` e mantenha `block log all` como base.
