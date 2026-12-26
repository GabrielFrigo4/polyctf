# Nivel 2 — Zonas & Rich Rules no firewalld

## Objetivo

Identificar a _rich rule_ na zona `internal` que libera trafego amplo (`10.0.0.0/8`) para a porta `8305/tcp`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/firewalld/zone"] --> B{"zone?"}
    B -- "public" --> C["Sem rich rules"]
    B -- "internal" --> D["Rich rule 8305/tcp + flag2.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8305/api/firewalld/zone?zone=internal"
```

## Mitigacao

Restrinja o CIDR de origem e audite regularmente com `firewall-cmd --list-all-zones`.
