# Writeup — s3-debian-systemd (Unit Hardening)

- **Nivel 1:** Diretivas como `ProtectSystem=strict`, `PrivateTmp=yes`, `NoNewPrivileges=yes` e `RestrictAddressFamilies` reduzem drasticamente a exposicao medida por `systemd-analyze security`.
- **Nivel 2:** Perfis AppArmor em modo `complain` registram desvios sem bloquear; em producao devem operar em `enforce` com caminhos especificos.
- **Nivel 3:** Atribuir apenas a capability necessaria (ex.: `cap_net_bind_service`) evita execucao completa como `root`.
