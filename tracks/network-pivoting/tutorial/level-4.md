# Nivel 4: Segmentacao Zero-Trust no Pivot

## Conceito de Seguranca

Aplicar `default-deny` no trafego encaminhado e restringir escopo no daemon SSH limita a superficie de movimentacao lateral mesmo se uma conta de salto for comprometida.

```mermaid
flowchart LR
    P[Default Deny] --> S[SSH Escopado]
    S --> Z[Segmentacao Zero-Trust]
```

## Exemplo Defensivo

```text
# sshd_config
AllowTcpForwarding local
PermitOpen 127.0.0.1:8443
```

Parametro de referencia: `<conceptual_placeholder>`.
