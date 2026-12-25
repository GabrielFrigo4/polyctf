# Writeup: CookieJar

A configuração original em `leaks/session_excerpt.js` aceitava atributos de sessão sem assinatura (`signed_hmac: false`), expostos ao JavaScript (`http_only: false`) e sem proteção `SameSite`. Ao exigir assinatura HMAC no servidor junto de `HttpOnly` e `SameSite=Strict`, o endpoint `/api/session` aprova o contrato e emite o recibo `COOKIE{signed_session_cookie_required}`.
