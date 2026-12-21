# TODO

## Fase 1 (MVP Local — Concluido em v0.1.0)

- [x] Nucleo Python 3.11+ stdlib (`security`, `flags`, `state`, `tracks`, `images`, `cloudinit`, `hypervisor`)
- [x] CLI (`doctor`, `track`, `up`, `down`, `reset`, `status`, `submit`, `web`)
- [x] Web UI local estrita em `127.0.0.1` (zero npm/CDN, tema claro/escuro, seletor Multi-SO)
- [x] Trilha piloto `tracks/pilot-01/` (Operation Meridian: Web, Host Multi-SO, Binario C11)
- [x] Suite de testes antifrageis offline (`unittest`) e auditoria `10/10`

## Fase 2 (Multi-SO Expandido e Rede Interna)

- [ ] Provisionamento automatizado de imagens base OpenBSD via `autoinstall(8)`
- [ ] AttackBox Debian headless integrada na mesma rede isolada QEMU
- [ ] Suporte nativo experimental a `bhyve` (FreeBSD) e `vmm` (OpenBSD) como backends opt-in
- [ ] Novos Track Packs focados em Solaris/illumos, NetBSD e Alpine Linux
