# Nivel 1: Delegacao de Comandos (sudo/doas/RBAC)

## Conceito de Seguranca

Regras de delegacao permissivas com argumentos curinga ou preservacao de ambiente ampliam desnecessariamente a superficie de privilegio local. Politicas seguras aplicam `env_reset` e restringem comandos e argumentos exatos.

```mermaid
flowchart LR
    U[Usuario analyst] --> P{env_reset & args exatos?}
    P -- Nao --> D[Recusar]
    P -- Sim --> A[Executar Escopado]
```

## Exemplo Defensivo

```text
Defaults env_reset
permit nopass analyst as ops cmd /usr/local/bin/status-check args --brief
```

Parametro de referencia: `<conceptual_placeholder>`.
