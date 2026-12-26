# Tutorial — Nível 1: Perfil de Hardening Binário (KernelLock)

Valide um perfil de conformidade exigindo conjunção de `RELRO` completo, memória `W^X` e sandboxing ativo.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[POST perfil parcial] --> B[compliant: false]
    B --> C[Ajustar relro=full, wx=true, sandbox=enabled]
    C --> D[compliant: true + audit_receipt.txt]
```

## Passo a Passo

1. Teste um perfil incompleto (guarda negativa):

```sh
curl -s -X POST http://127.0.0.1:8095/api/compliance \
  -H 'Content-Type: application/json' \
  -d '{"relro":"partial","wx":true,"sandbox":"disabled"}'
```

2. Submeta o perfil endurecido completo:

```sh
curl -s -X POST http://127.0.0.1:8095/api/compliance \
  -H 'Content-Type: application/json' \
  -d '{"relro":"full","wx":true,"sandbox":"enabled"}'
```
