# Nivel 1 — Manifestos SMF & Propriedades

## Objetivo

Localizar uma propriedade sensivel exposta diretamente no manifesto XML SMF de `svc:/site/sunlit:default`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/smf/manifest"] --> B["Parse XML ElementTree"]
    B --> C{"prop?"}
    C -- "config/bind_addr" --> D["127.0.0.1"]
    C -- "config/secret_token" --> E["Expoe flag1.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8304/api/smf/manifest?fmri=svc:/site/sunlit:default&prop=config/secret_token"
```

## Mitigacao

Armazene segredos fora de propriedades SMF legiveis e aplique `read_authorization` restrita.
