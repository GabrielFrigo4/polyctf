# CookieJar: Sessão Assinada no Cliente

Desafio de nível **Fácil** focado em **Frontend e Lógica** (porta `8096`).

## Objetivo

Inspecione o contrato de sessão em `leaks/session_excerpt.js` e valide no endpoint `/api/session` por que cookies sem assinatura HMAC e sem flags `HttpOnly`/`SameSite` permitem alteração indevida no cliente.
