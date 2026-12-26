# Nivel 1: Triagem de Autenticacao & Timeline

## Conceito de Seguranca

A correlacao de eventos de autenticacao em UTC permite estabelecer a linha do tempo inicial de um incidente e distinguir ruido de acessos efetivos. Centralizar logs imutaveis entre Linux, BSD e illumos evita lacunas de visibilidade.

```mermaid
flowchart LR
    L[auth.log / journald] --> P[Parser UTC]
    P --> T[Linha do Tempo]
    T --> V[Contencao Inicial]
```

## Exemplo Defensivo

```sh
awk '/Accepted/ {print $1, $2, $3}' /var/log/auth.log | tail -n 20
```

Parametro de referencia: `<conceptual_placeholder>`.
