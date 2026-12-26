# Walkthrough — CookieJar Nivel 1

```mermaid
flowchart LR
    A[/login] --> B[Cookie sem HMAC]
    B --> C[Validacao de role]
    C --> D[/admin]
```

Em aplicacoes reais, nunca confie em atributos de privilegio armazenados no cliente sem assinatura HMAC (ou sessao opaca no servidor).
