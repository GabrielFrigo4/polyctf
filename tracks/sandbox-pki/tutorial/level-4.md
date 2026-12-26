# Nivel 4: Rotacao & Politica de Cifras

## Conceito de Seguranca

Politicas modernas devem exigir TLS 1.3 (ou 1.2 endurecido) e verificar listas de revogacao (CRL/OCSP) antes de aceitar certificados apresentados na negociacao.

```mermaid
flowchart LR
    T[Handshake TLS] --> P{TLS 1.3?}
    P -- Sim --> CRL{Nao Revogado?}
    CRL -- Sim --> OK[Sessao Segura]
```

## Exemplo Defensivo

```text
ssl_protocols TLSv1.3;
ssl_crl /etc/ssl/crl.pem;
```

Parametro de referencia: `<conceptual_placeholder>`.
