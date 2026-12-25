# Validação no Cliente vs Servidor

Regras de autorização e preço aplicadas apenas na interface web podem ser alteradas antes do envio HTTP.

- Sempre reavalie perfis, descontos e permissões no backend.
- Nunca aceite campos como `role`, `tier` ou `approved` diretamente do corpo JSON do cliente.
