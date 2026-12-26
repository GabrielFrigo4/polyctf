# Nivel 2: Auditoria de Regras de Firewall

## Conceito de Seguranca

A ordem de avaliacao (`first-match` vs `last-match`) altera qual regra prevalece em caso de sobreposicao. Revisar regras efetivas com `block log all` reduz o risco de excecoes permissivas acidentais.

```mermaid
flowchart LR
    R[Regras PF/NFT] --> E{Ordem de Avaliacao}
    E --> D[Politica Efetiva]
```

## Exemplo Defensivo

```text
block log all
pass in on internal proto tcp to port 8443 keep state
```

Parametro de referencia: `<conceptual_placeholder>`.
