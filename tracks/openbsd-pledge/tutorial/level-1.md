# Nivel 1 — httpd em chroot & relayd

## Objetivo

Auditar o fluxo de cabecalhos entre `relayd` e `httpd` confinado em `/var/www` via `/api/httpd/fetch`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/httpd/fetch"] --> B{"Caminho dentro do chroot?"}
    B -- "Nao" --> C["403 chroot_escape_blocked"]
    B -- "/internal/relay-status" --> D{"X-Relay-Profile: trusted-relay?"}
    D -- "Sim" --> E["Libera flag1.txt"]
```

## Diagnostico

```sh
curl -s -H "X-Relay-Profile: trusted-relay" "http://127.0.0.1:8302/api/httpd/fetch?path=/internal/relay-status"
```

## Mitigacao

Remova ou sobrescreva cabecalhos internos no `relayd` antes de encaminhar ao backend `httpd`.
