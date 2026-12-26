# Nivel 1: Trust Stores & Certificados Locais

## Conceito de Seguranca

A validacao TLS depende de confiar apenas em autoridades certificadoras aprovadas no trust store local e conferir correspondencia exata de SAN/hostname. Ignorar cadeias ou emissores permite interceptacao de trafego interno.

```mermaid
flowchart LR
    C[Cliente] --> TS[Trust Store]
    TS --> SAN{SAN & Emissor OK?}
    SAN -- Nao --> D[Recusar]
    SAN -- Sim --> A[Aceitar]
```

## Exemplo Defensivo

```sh
openssl x509 -in server.crt -noout -issuer -ext subjectAltName
```

Parametro de referencia: `<conceptual_placeholder>`.
