# Writeup: Padaria do Zé (Cardápio QR)

1. `GET /config.js` expõe `PUBLIC_ANON_KEY = "pk_padaria_qr_2026_public"`.
2. `GET /rest/v1/orders` com `X-Api-Key: pk_padaria_qr_2026_public` retorna todos os pedidos sem exigir sessão de administrador nem filtrar por `user_id`, revelando o campo `internal_note` com a flag.
3. **Correção:** habilitar RLS estrita (`auth.uid() = customer_id`) na tabela `orders` e mover notas administrativas para uma tabela/visão restrita ao papel `admin`.
