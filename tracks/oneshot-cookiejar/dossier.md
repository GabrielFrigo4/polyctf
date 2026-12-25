# Dossiê: Operação CookieJar

## Contexto

O time de suporte lançou um widget web interno que armazena o estado de sessão diretamente em atributos do cliente. A equipe de segurança pediu uma auditoria rápida antes da publicação.

## Superfície de Auditoria

- Endpoint: `POST /api/session` (porta `8096`)
- Artefato vazado: `leaks/session_excerpt.js`

## Checklist Defensivo

1. Verifique se a integridade da sessão depende de HMAC validado no servidor.
2. Confirme se o cookie define `HttpOnly`, `Secure` e `SameSite=Lax` ou `Strict`.
3. Submeta o contrato corrigido para obter o recibo de conformidade.
