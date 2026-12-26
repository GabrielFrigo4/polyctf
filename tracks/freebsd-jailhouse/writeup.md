# Writeup — s3-freebsd-jailhouse (Jailhouse ZFS)

- **Nivel 1:** Flags `allow.*` excessivas em `jail.conf` ampliam a superficie do kernel acessivel a partir da Jail.
- **Nivel 2:** Snapshots ZFS preservam arquivos antigos mesmo apos remocao no dataset ativo; `zfs allow` deve ser minimo.
- **Nivel 3:** `Capsicum` exige fechar ou restringir descritores com `cap_rights_limit` antes de `cap_enter(2)`.
- **Nivel 4:** Isolamento forte no FreeBSD combina Jail minima, `rc.d` sem root e filtragem estrita no `pf`/`ipfw`.
