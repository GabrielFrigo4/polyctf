# Dossiê: FreeBSD Jailhouse (S3 Hardening)

Trilha nativa FreeBSD cobrindo fronteiras de `jail.conf`, delegação ZFS (`zfs allow` e snapshots), sandboxing de descritores com Capsicum (`cap_enter(2)` / `cap_rights_limit`) e filtragem com `pf`.

## Objetivo

Validar cada camada de isolamento nativo do FreeBSD (`L1`–`L4`) e coletar as flags `POLYCTF{...}`.
