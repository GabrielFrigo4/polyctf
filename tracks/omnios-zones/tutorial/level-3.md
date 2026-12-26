# Nivel 3 — Native Zones & Observabilidade DTrace

## Objetivo

Detectar uma montagem `lofs` gravavel que quebra o isolamento de sistema de arquivos da zone `sunlit-app`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/zone/config"] --> B{"lofs rw presente?"}
    B -- "sunlit-strict" --> C["403 isolada"]
    B -- "sunlit-app" --> D["Libera flag3.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8304/api/zone/config?zone=sunlit-app&check=lofs"
```

## Mitigacao

Remova montagens `lofs` gravaveis e restrinja `limitpriv` ao conjunto minimo `default`.
