# Almanaque: FreeBSD Jails, ZFS e Capsicum

- **Jails**: liste parâmetros ativos com `jls -n` e evite habilitar `allow.mount` ou `allow.raw_sockets` sem necessidade estrita.
- **ZFS**: delegue datasets dedicados com `zfs set jailed=on` e use snapshots read-only para rollback instantâneo.
- **Capsicum**: entre em capability mode via `cap_enter(2)` e restrinja file descriptors com `cap_rights_limit(2)`.
