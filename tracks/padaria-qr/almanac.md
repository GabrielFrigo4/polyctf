# Almanaque: Auditoria de Apps PaaS / BaaS

- Chaves `anon` / `publishable` no frontend **são públicas por design**; a segurança depende inteiramente das políticas de autorização no backend (RLS / RBAC).
- Sempre audite `/config.js`, `/env.js` e respostas JSON de `/rest/v1/*` filtrando por tabelas não exibidas na UI (`orders`, `users`, `invoices`, `audit_logs`).
