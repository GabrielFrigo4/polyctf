# Nivel 3: Encaminhamento AttackBox -> Pivot -> Alvo

## Conceito de Seguranca

Encaminhamento de portas deve ser restrito por lista de permissao (`PermitOpen`) e limitado a destinos autorizados em loopback ou sub-redes dedicadas, evitando acesso lateral amplo.

```mermaid
flowchart LR
    A[Cliente] --> R[Relay Autorizado]
    R --> I[Servico Loopback]
```

## Exemplo Defensivo

```text
AllowTcpForwarding local
PermitOpen 127.0.0.1:8443
```

Parametro de referencia: `<conceptual_placeholder>`.
