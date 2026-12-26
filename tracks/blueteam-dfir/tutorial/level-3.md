# Nivel 3: Correlacao de Rede & Firewall

## Conceito de Seguranca

Registros de bloqueio de firewall revelam tentativas de comunicacao fora da politica prevista e permitem cruzar origem, destino e janela temporal com eventos locais de autenticacao.

```mermaid
flowchart LR
    FW[pflog / nftables] --> C[Correlacao Temporal]
    AU[auth.log] --> C
    C --> EV[Fluxo Anomalo Identificado]
```

## Exemplo Defensivo

```sh
grep 'BLOCK' /var/log/pflog.txt
```

Parametro de referencia: `<conceptual_placeholder>`.
