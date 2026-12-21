# PolyCTF

Orquestrador local, offline e multi-SO para plataformas de treinamento de ciberseguranca e Capture The Flag (CTF), escrito em Python 3.11+ stdlib puro (zero dependencias externas de runtime).

## Visao Geral

O **PolyCTF** executa trilhas declarativas de desafios reais em multiplos sistemas operacionais lado a lado para ensinar diferencas praticas de arquitetura, servicos, privilegios e mitigacoes de memoria:

- **Debian 64 (`debian64`):** `systemd`, `sudo`, `glibc` e `cloud-init` completo.
- **FreeBSD (`freebsd`):** `rc.d`, `doas`, `jemalloc`, UEFI e `nuageinit`.
- **OpenBSD (`openbsd` — Hardcore Mode):** `rc.d`, `doas`, `pf`, `W^X`, `KARL`, `RETGUARD`, `mimmutable(2)`, `pinsyscalls(2)`, `pledge(2)` e `unveil(2)`.

## Principios de Seguranca e Isolamento

1. **Zero privilegios root:** rede QEMU em user-mode (`-netdev user,restrict=on`), sem TAP ou bridges no host.
2. **Isolamento estrito em `127.0.0.1`:** tanto a Web UI quanto os redirecionamentos `hostfwd` do QEMU rejeitam `0.0.0.0` e interfaces externas.
3. **Discos Copy-on-Write (`qcow2`):** imagens base imutaveis (`0444`) com overlays efemeros criados e descartados em milissegundos no `reset`.
4. **Flags dinamicas (HMAC-SHA256):** derivadas por instalacao (`POLYCTF{<hex32>}`), sem flags fixas no codigo-fonte, verificadas em tempo constante (`hmac.compare_digest`).
5. **Importacao segura de Track Packs:** validacao de `track.toml` em sandbox, `core.hooksPath=/dev/null` e bloqueio de traversal.

## Uso Rapido

```sh
make doctor
make web
```

Acesse `http://127.0.0.1:8787` no navegador ou opere diretamente pela CLI:

```sh
python3 -m polyctf doctor
python3 -m polyctf track list
python3 -m polyctf up pilot-01 --os debian64 --dry-run
python3 -m polyctf submit pilot-01 --os debian64 --level 1 "POLYCTF{...}"
```

## Trilha Piloto: `pilot-01` (Operation Meridian)

Localizada em `tracks/pilot-01/`, demonstra tres classes de vulnerabilidade com provisionamento divergente por SO:

1. **Nivel 1 (`level1_web`):** portal de chamados em Python stdlib + SQLite (SQLi + IDOR, porta `8081`).
2. **Nivel 2 (`level2_host`):** enumeracao e escalacao local em servico de sistema (`systemd`/`sudo` vs `rc.d`/`doas`/`pf`, porta `22`).
3. **Nivel 3 (`level3_bin`):** binario C11 portavel (`meridian_svc.c`) expondo diferencas de exploracao entre `glibc`, `jemalloc` e mitigacoes do OpenBSD (porta `8083`).

## Validacao Local

```sh
make check
make test
make audit
```
