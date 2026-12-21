# PolyCTF

Orquestrador local, offline e multi-SO para plataformas de treinamento de ciberseguranca e Capture The Flag (CTF), escrito em Python 3.11+ stdlib puro (zero dependencias externas de runtime).

## Arquitetura em 4 Secoes + AttackBox

O **PolyCTF** organiza o treinamento em quatro secoes complementares, 100% congruentes ao ecossistema `Shell` e com resolucao dinamica da versao oficial mais recente de cada sistema (zero hardcoding de releases):

1. **Secao 1 (`containers`, Containers de Sistema por Host, opt-in explicito):**
    - **Linux (`incus`):** `debian`, `rocky`, `alpine`.
    - **FreeBSD (`jail` / BastilleBSD + Linuxulator):** `freebsd`, `devuan`, `alpine`.
    - **illumos / OmniOS (`zone` / LX Zone, experimental):** `omnios`, `devuan`, `alpine`.
2. **Secao 2 (`vms`, VMs Genericas Multi-SO nos 7 SOs):** `debian`, `rocky`, `alpine`, `freebsd`, `openbsd`, `netbsd` e `omnios`, cobrindo bare-metal, LPE dedicado, Blue Team/DFIR, Network Pivoting/Firewalls e containers efemeros (`podman`/`docker`/jails/zones) + PKI/mTLS.
3. **Secao 3 (`specialized`, 7 Trilhas Assinatura por SO):** uma trilha exclusiva por sistema operacional explorando recursos nativos (`Capsicum`/Jails/ZFS no FreeBSD, `pledge`/`unveil`/`pf` no OpenBSD, `PaX`/`Veriexec`/`npf` no NetBSD, `Zones`/`SMF`/`RBAC`/`DTrace` no OmniOS, `SELinux`/`firewalld`/Podman no Rocky, `systemd`/AppArmor no Debian e `musl`/`OpenRC`/`su-exec` no Alpine).
4. **Secao 4 (`binexp`, Matriz Cross-OS nos 7 SOs):** quatro modulos C11 portaveis (`b1` stack, `b2` heap, `b3` format/bounds, `b4` syscall sandbox) comparando mitigacoes lado a lado entre `glibc`, `musl`, `jemalloc`, `otto malloc`, `PaX` e `illumos`.
5. **AttackBox Multi-SO (`vm` ou `container`):** maquina atacante descartavel conectada ao alvo via arena privada `net1` (UNIX socket ou loopback `127.0.0.1`), evitando poluir o sistema host.

## Principios de Seguranca e Isolamento

1. **VMs QEMU 100% unprivileged:** rede de controle em `-netdev user,restrict=on` (`127.0.0.1`) e arena privada `net1` em UNIX socket ou loopback (proibido `mcast`).
2. **Containers de Sistema opt-in (`--allow-system-containers`):** fail-closed por padrao, sem elevacao silenciosa (`sudo`/`doas`/`pfexec`) e com bloqueio de bind-mounts perigosos.
3. **Download dinamico endurecido:** allowlist estrita de dominios oficiais HTTPS por SO, revalidacao de redirect, teto anti-bomb e verificacao `SHA512`/`SHA256` em tempo constante.
4. **Flags dinamicas (HMAC-SHA256):** derivadas por instalacao (`POLYCTF{<hex32>}`), gravacao atomica de `secret.key` e validacao via `hmac.compare_digest`.
5. **Web UI blindada em `127.0.0.1`:** CSP com `frame-ancestors 'none'`, zero `innerHTML`, zero npm/CDN e writeups desbloqueaveis pos-flag.

## Uso Rapido

```sh
make doctor
make web
```

Acesse `http://127.0.0.1:8787` no navegador ou opere diretamente pela CLI:

```sh
python3 -m polyctf doctor
python3 -m polyctf catalog
python3 -m polyctf track list --section vms
python3 -m polyctf up pilot-01 --os debian --dry-run
python3 -m polyctf compare s4-binexp-matrix
python3 -m polyctf attackbox up --os debian --mode vm --dry-run
python3 -m polyctf submit pilot-01 --os debian --level 1 "POLYCTF{...}"
```

## Validacao Local

```sh
make check
make test
make audit
```
