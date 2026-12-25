# Serviços de Inicialização no Unix

Cada sistema operacional organiza seus serviços de forma própria: `systemd` ou `OpenRC` no Linux, `rc.d` nos BSDs e `SMF` no illumos.

- Verifique sempre qual usuário executa o daemon (`User=` ou `command_user`).
- Confirme permissões `0600` ou `0640` em arquivos com credenciais.
