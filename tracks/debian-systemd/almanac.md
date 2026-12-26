# Almanaque: systemd, AppArmor e Capabilities

- **Inspeção de units**: `systemd-analyze security <servico>` mostra o score de exposição.
- **Diretivas essenciais**: `NoNewPrivileges=yes`, `ProtectSystem=strict`, `PrivateTmp=yes`, `CapabilityBoundingSet=`.
- **AppArmor**: verifique perfis ativos com `aa-status` e garanta modo `enforce` em produção.
