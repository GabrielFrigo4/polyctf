# Nivel 1: Topologia & Mapeamento do Pivot

## Conceito de Seguranca

Hosts bastion ou pivot ficam na fronteira entre segmentos de rede e devem expor apenas rotas e interfaces estritamente necessarias. Mapear a topologia permite validar se servicos internos estao isolados do trafego externo.

```mermaid
flowchart LR
    A[AttackBox] --> P[Pivot]
    P --> T[Alvo Interno]
```

## Exemplo Defensivo

```sh
netstat -rn
sockstat -4 -l
```

Parametro de referencia: `<conceptual_placeholder>`.
