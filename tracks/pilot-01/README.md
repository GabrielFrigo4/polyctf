# Trilha Piloto: pilot-01 (Operation Meridian)

Trilha educacional multi-SO para o PolyCTF demonstrar diferencas de administracao, servicos e arquitetura entre Debian 64, FreeBSD e OpenBSD.

## Estrutura

- `track.toml`: manifesto declarativo com niveis, portas, dicas e notas comparativas por SO.
- `level1_web/`: servico HTTP em Python 3 stdlib + SQLite (`127.0.0.1:8081`).
- `level2_host/`: scripts POSIX de provisionamento comparativo (`systemd` vs `rc.d`).
- `level3_bin/`: utilitario C11 portavel (`meridian_svc.c`) e `Makefile` POSIX.
