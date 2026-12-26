# Nivel 2 — Superficie pledge(2) & unveil(2)

## Objetivo

Validar uma politica minima de `pledge(2)` (`stdio,rpath`) e `unveil(2)` somente leitura em `/api/pledge/eval`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/pledge/eval"] --> B{"Apenas stdio,rpath?"}
    B -- "Nao" --> C["403 excess_pledge_promises"]
    B -- "Sim" --> D{"unveil somente leitura?"}
    D -- "Sim" --> E["Libera flag2.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8302/api/pledge/eval?promises=stdio,rpath&unveil=/var/lib/polyctf:r&syscall=open&path=/var/lib/polyctf/flag2.txt"
```

## Mitigacao

Chame `unveil(NULL, NULL)` para selar o namespace e reduza promessas de `pledge(2)` apos a inicializacao.
