# Nivel 4: Fronteira de Servico Endurecida

## Conceito de Seguranca

Combinar `noexec`, `nosuid`, `env_reset` e `NoNewPrivileges` garante defesa em profundidade, impedindo que um processo de servico amplie privilegios alem da fronteira projetada.

```mermaid
flowchart LR
    E[noexec] --> N[nosuid]
    N --> G[NoNewPrivileges]
    G --> H[Fronteira Endurecida]
```

## Exemplo Defensivo

```ini
[Service]
NoNewPrivileges=true
```

Parametro de referencia: `<conceptual_placeholder>`.
