# Writeup — s3-openbsd-pledge (Pledge & Iron)

- **Nivel 1:** `httpd` e `relayd` operam em chroot por padrao; falhas surgem de blocos `location` permissivos ou cabecalhos nao filtrados.
- **Nivel 2:** `pledge(2)` e `unveil(2)` devem ser reduzidos imediatamente apos inicializar recursos, evitando promessas amplas como `exec` ou `wpath` desnecessarios.
- **Nivel 3:** `doas.conf` com `cmd` e `args` exatos somado a `pf` default-deny minimiza o impacto de acesso local.
- **Nivel 4:** Combinar chroot, `pledge`/`unveil`, `doas` e `pf` entrega defesa em profundidade nativa no OpenBSD.
