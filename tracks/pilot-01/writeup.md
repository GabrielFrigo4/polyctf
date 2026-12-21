# Writeup — pilot-01 (Operation Meridian)

## Nivel 1 — Portal Meridian (Web & Controle de Acesso)

- **Causa raiz:** `/tickets?id=<n>` omite o filtro de propriedade (`owner != 'admin'`) presente na listagem geral, e `/admin/export` confia no cabecalho `X-Meridian-Role` enviado pelo cliente.
- **Mitigacao:** Validar identidade e papel exclusivamente em sessao no servidor e aplicar checagem de autorizacao em toda consulta por ID.

## Nivel 2 — Auditoria de Servicos Multi-SO

- **Causa raiz:** Politicas de delegacao amplas (`sudoers` em Debian/Rocky, `doas.conf` em Alpine/FreeBSD/OpenBSD/NetBSD e `exec_attr` RBAC em OmniOS) permitem que `analyst` cruze a fronteira do usuario de servico para ler `flag2.txt` (`0640`).
- **Comparacao:** `systemd` + `sudo` vs `OpenRC` + `doas` vs `rc.d` + `doas` (+ `pf`/`npf`) vs `SMF` + `RBAC`.
- **Mitigacao:** Restringir argumentos, ambiente e usuarios de servico ao minimo necessario; manter firewall ativo mesmo em loopback/segmento interno.

## Nivel 3 — Analise de Binario C11 & Mitigacoes

- **Causa raiz:** `meridian_svc.c` demonstra validacao de token e comparacao de superficies de memoria entre SOs.
- **Mitigacao:** Habilitar PIE, Full RELRO, stack protector e, onde suportado, sandboxing de runtime (`seccomp`, `Capsicum`, `pledge`/`unveil`, `PaX`).
