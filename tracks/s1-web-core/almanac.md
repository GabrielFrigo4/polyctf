# Almanaque: Controle de Acesso Web

- **Autorização server-side**: nunca derive papéis de cabeçalhos enviados pelo cliente (`X-Role`, `X-Forwarded-User`).
- **Prevenção de IDOR**: aplique predicado de posse (`WHERE id = ? AND owner_id = ?`) em toda consulta parametrizada.
- **Hardening de estado**: armazene segredos fora de `/tmp` com permissão `0640` e valide escopos de sessão opacos.
