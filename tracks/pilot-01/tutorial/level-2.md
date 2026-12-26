# Tutorial — Nível 2: Auditoria de Serviços Multi-SO

Neste nível você compara como sete sistemas operacionais gerenciam daemons, delegação de privilégios e permissões `0640` sobre `flag2.txt`.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[Identificar init do SO] --> B[Inspecionar unidade meridian_relay]
    B --> C[Auditar sudoers / doas.conf / RBAC]
    C --> D[Ler flag2.txt com permissões 0640]
```

## Mapa por Sistema Operacional

- **Debian / Rocky:** `systemd` + `/etc/sudoers.d/meridian` (+ SELinux / `firewalld` no Rocky)
- **Alpine:** `OpenRC` + `/etc/doas.d/meridian.conf`
- **FreeBSD / OpenBSD / NetBSD:** `rc.d` + `doas.conf` (+ `pf`/`npf`)
- **OmniOS:** `SMF` (`svcadm`) + perfil RBAC em `/etc/security/exec_attr`

```sh
ls -l /var/lib/polyctf/flag2.txt
```
