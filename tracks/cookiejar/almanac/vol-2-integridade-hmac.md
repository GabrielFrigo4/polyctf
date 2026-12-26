# Volume 2: Integridade com HMAC

Quando dados de sessão ficam em cookie (stateless), o servidor precisa assinar o payload com uma chave secreta usando **HMAC-SHA256** e comparar a assinatura em tempo constante (`hmac.compare_digest`).

> Nunca confie em campos como `role` ou `is_admin` enviados pelo navegador sem verificação criptográfica no backend.
