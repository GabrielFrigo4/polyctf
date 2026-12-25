# Dossiê: OpenBSD Pledge & Unveil (S3 Hardening)

Auditoria das defesas nativas do OpenBSD: confinamento `chroot /var/www` no `httpd`/`relayd`, restrição de syscalls e filesystem com `pledge(2)` e `unveil(2)`, `doas.conf` restrito e `pf` default-deny.

## Objetivo

Validar cada defesa nativa (`L1`–`L4`) e coletar as quatro flags `POLYCTF{...}`.
