# Nivel 3: Servico mTLS & Validacao de Cliente

## Conceito de Seguranca

mTLS autentica ambas as pontas da conexao usando certificados assinados por uma CA interna. Chaves privadas com permissoes frouxas (`0644`) comprometem a identidade criptografica do servico e devem ser restritas a `0600`.

```mermaid
flowchart LR
    C[Cert Cliente] --> S[Servidor mTLS]
    S --> K{"Chave 0600?"}
    K -- Sim --> OK[Canal Autenticado]
```

## Exemplo Defensivo

```sh
chmod 0600 /etc/ssl/private/service.key
```

Parametro de referencia: `<conceptual_placeholder>`.
