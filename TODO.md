# TODO

## Fase 1 (MVP Local — Concluido em v0.1.0)

- [x] Nucleo Python 3.11+ stdlib (`security`, `flags`, `state`, `tracks`, `images`, `cloudinit`, `hypervisor`)
- [x] CLI (`doctor`, `track`, `up`, `down`, `reset`, `status`, `submit`, `web`)
- [x] Web UI local estrita em `127.0.0.1` (zero npm/CDN, tema claro/escuro)
- [x] Trilha piloto `tracks/pilot-01/` e suite inicial de testes offline

## Fase 2 (Superonda Multi-SO 4 Secoes + AttackBox — Concluido em v0.2.0)

- [x] Catalogo dinamico Zero-Hardcoding para os 7 SOs de VM (`debian`, `rocky`, `alpine`, `freebsd`, `openbsd`, `netbsd`, `omnios`) com allowlist HTTPS e verificacao criptografica
- [x] Backends opt-in de Containers de Sistema por host (`incus`/Linux, `jail`/FreeBSD, `zone`/illumos experimental)
- [x] AttackBox Multi-SO descartavel (VM ou Container) com arena isolada `net1` (UNIX socket / `127.0.0.1`)
- [x] Web UI modular em 4 secoes (`Containers`, `VMs`, `Por SO`, `BinExp Matrix`), painel AttackBox, comparador de SOs e writeups desbloqueaveis pos-flag
- [x] 14 trilhas declarativas completas (`s1-web-core`, `pilot-01` 7 SOs, `s2-lpe-arena`, `s2-blueteam-dfir`, `s2-network-pivoting`, `s2-sandbox-pki`, 7 trilhas especializadas `s3-*`, e `s4-binexp-matrix` com 4 modulos C11)
- [x] Suite antifragil offline completa (14 arquivos de teste) e auditoria `10/10`

## Fase 3 (Automacao em Hosts Nativos)

- [ ] Provisionamento automatizado de imagens base OpenBSD/NetBSD via `autoinstall(8)` em runner dedicado
- [ ] Validacao E2E em host real OmniOS/illumos para promover backend `zone` de experimental para estavel
- [ ] Suporte nativo experimental a `bhyve` (FreeBSD) e `vmm` (OpenBSD) como aceleradores opt-in
