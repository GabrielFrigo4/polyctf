# Nivel 4 — Postura Hardcore Consolidada

## Objetivo

Verificar simultaneamente os quatro controles estruturais do OpenBSD no endpoint `/api/hardcore/verify`.

## Fluxo

```mermaid
flowchart LR
    A["chroot=/var/www"] --> E{"Todos verdadeiros?"}
    B["pledge=stdio,rpath"] --> E
    C["doas_mode=0600"] --> E
    D["pf_default=block"] --> E
    E -- "Sim" --> F["Libera flag4.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8302/api/hardcore/verify?chroot=/var/www&pledge=stdio,rpath&doas_mode=0600&pf_default=block"
```

## Mitigacao

Combine `pfctl -nf`, `doas -C`, `chroot`, `pledge(2)` e `unveil(2)` em verificacoes continuas.
