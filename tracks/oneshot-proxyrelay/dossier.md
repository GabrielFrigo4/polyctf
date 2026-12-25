# Dossiê: Operação ProxyRelay

## Contexto

Um serviço interno dispara webhooks para parceiros. A checagem atual usa apenas `startswith()`, abrindo margem para desvios de parser e [[SSRF]].

## Superfície de Auditoria

- Endpoint: `POST /api/relay` (porta `8097`)
- Artefato vazado: `leaks/relay_policy.py`

## Checklist Defensivo

1. Exija parse canônico (`urllib.parse.urlparse`) com esquema `https`.
2. Valide `hostname` contra lista exata (`hooks.internal.local`).
3. Rejeite redirecionamentos abertos e endereços loopback/privados não autorizados.
