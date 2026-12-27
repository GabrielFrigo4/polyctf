# Familia illumos no PolyCTF: OmniOS

O **illumos** é o herdeiro de código aberto do ecossistema SVR4/Solaris. No PolyCTF, ele é representado pelo **OmniOS**, trazendo um modelo maduro de serviços, privilégios finos, virtualização leve e ABI de sistema que difere profundamente tanto do Linux quanto dos três BSDs.

## OmniOS em profundidade

- **ABI única via `libc.so.1`:** no illumos, a interface oficial de sistema é a `libc.so.1`, não números brutos de syscall. Binários que disparam syscalls diretas em assembly não possuem garantia de estabilidade entre versões do kernel.
- **Zones nativas e LX brand:** **Zones** ([[Zones]]) isolam ambientes completos com rede virtual Crossbow e controle de recursos sobre o mesmo kernel. A marca **LX** permite executar workloads Linux com tradução de syscalls dentro de uma zone dedicada.
- **SMF (Service Management Facility):** substitui scripts tradicionais de init por manifestos XML e uma árvore explícita de dependências gerenciada por `svcs` e `svcadm`, com diagnóstico de causa raiz (`svcs -xv`) e reinício automático de falhas.
- **Privilégios finos e RBAC:** `privileges(7)` divide o poder tradicional de `root` em permissões granulares atribuídas por processo, serviço ou papel (_Role-Based Access Control_).
- **ZFS, DTrace e bhyve:** observabilidade em tempo real com DTrace, armazenamento robusto com snapshots/datasets em ZFS e virtualização completa nativa com `bhyve` portado para o illumos (rodando dentro de branded zones).
- **Empacotamento e caminhos:** base SVR4 com extras sob `/opt` e `/opt/ooce`, pacotes IPS (`pkg`) e suporte complementar a `pkgsrc`.

```mermaid
flowchart TD
    GZ[Global Zone - Kernel illumos + ZFS + Crossbow] --> NZ[Native Zone: Servicos SMF + privileges]
    GZ --> LX[LX Branded Zone: Workloads Linux]
    GZ --> BH[bhyve Zone: VM Completa FreeBSD/Linux/Windows]
    NZ --> LIBC[libc.so.1: Unica ABI Publica]
```

## Comparativo: illumos (OmniOS) vs. Linux e FreeBSD

| Dimensão                | OmniOS (illumos)                    | FreeBSD                | Linux                            |
| ----------------------- | ----------------------------------- | ---------------------- | -------------------------------- |
| ABI pública do kernel   | `libc.so.1`                         | `libc` integrada       | Syscalls estáveis                |
| Gerenciador de serviços | SMF (`svcs` / `svcadm`)             | `rc.d` (`service`)     | `systemd` / `OpenRC` / `runit`   |
| Isolamento leve nativo  | [[Zones]] + Crossbow                | [[Jail]] + VNET        | Namespaces + cgroups             |
| Privilégios granulares  | `privileges(7)` + RBAC (`pfexec`)   | Capsicum (`cap_enter`) | Capabilities + `seccomp`         |
| Observabilidade nativa  | DTrace de fábrica                   | DTrace de fábrica      | `eBPF` / `perf`                  |
| Caminhos de extras      | `/opt`, `/opt/ooce`, `/usr/gnu/bin` | `/usr/local`           | `/usr/bin`, `/opt`               |
| Pacotes principais      | IPS (`pkg`) + `pkgsrc`              | `pkg` / Ports          | `apt` / `dnf` / `apk` / `pacman` |

## Comandos essenciais de operação e auditoria no OmniOS

```sh
# 1. Identidade do sistema e privilegios do processo atual
uname -a
cat /etc/release
id
ppriv -e $$

# 2. Servicos gerenciados pelo SMF e diagnostico de falhas
svcs -a | grep online | head -n 25
svcs -xv
svcs -l network/ssh

# 3. Zones e datasets ZFS
zoneadm list -cv
zfs list -o name,used,avail,mountpoint | head -n 25

# 4. Rede (Crossbow / IPADM) e portas em escuta
dladm show-link
ipadm show-addr
netstat -anP tcp | grep LISTEN

# 5. Inspecionar binarios ELF com ferramenta nativa SVR4
file /usr/bin/ls
elfdump -e -p /usr/bin/ls | head -n 30

# 6. Rastrear chamadas de biblioteca/sistema de um comando
truss /usr/bin/id 2>&1 | head -n 25
```

## O modelo `privileges(7)` e RBAC na prática

Em vez de conceder `root` total (UID 0) a um servidor web apenas para fazer bind na porta `80` ou `443`, o OmniOS permite conceder **somente** o privilégio `net_privaddr` via SMF ou `ppriv`:

- `basic`: conjunto mínimo de um usuário comum (abrir arquivos permitidos, criar processos, rede básica).
- `net_privaddr`: permite bind em portas abaixo de 1024 sem UID 0.
- `file_dac_read` / `file_dac_search`: leitura além das permissões DAC comuns.
- `pfexec`: executa comandos autorizados no perfil RBAC (`/etc/security/exec_attr`) em vez de depender apenas de `sudo`.

```sh
# Listar privilegios que o sistema conhece e sua descricao
ppriv -l | head -n 20

# Testar execucao com privilegio reduzido (sem fork/exec extras)
ppriv -e -D -s A=basic,-proc_fork,-proc_exec -- /usr/bin/cat /etc/release
```

## Por que SmartOS e OpenIndiana ficaram de fora

- **SmartOS:** excelente plataforma de datacenter, mas sua arquitetura **live-USB / RAM-boot** e fluxos operacionais orientados a hipervisor de frota fogem do modelo direto de VM/contêiner didático para laboratórios locais individuais. O OmniOS já cobre Zones, ZFS, DTrace, SMF e `bhyve` em instalação persistente convencional.
- **OpenIndiana:** tem foco histórico em **desktop legado** (ambiente gráfico e compatibilidade voltada ao usuário final). Para um laboratório CTF de servidores, segurança e isolamento, essa superfície adicional não agrega ganho tático sobre o OmniOS.

## Armadilhas comuns para quem vem do Linux ou BSD

- **Tentar usar `readelf` ou `ss`:** use `elfdump` para inspecionar ELF e `netstat -anP tcp` para portas TCP.
- **Ignorar a diferença entre `/usr/bin` e `/usr/gnu/bin`:** utilitários como `sed`, `grep`, `tar` e `ps` em `/usr/bin` seguem convenções SVR4/POSIX estritas; versões GNU ficam em `/usr/gnu/bin` quando instaladas.
- **Fazer syscall direta em assembly:** nunca assuma estabilidade numérica de syscall no illumos; passe sempre pela `libc.so.1`.
- **Editar `/etc/init.d` esperando gerenciar serviços:** no OmniOS, serviços pertencem ao SMF (`svcadm enable/disable/restart`, `svccfg`).

## Contramedidas e boas práticas no OmniOS

1. Isole cada serviço exposto em sua própria **Zone** com dataset ZFS e rede virtual Crossbow dedicada.
2. Remova privilégios desnecessários no manifesto SMF (use `ppriv -e` para validar antes de publicar).
3. Mantenha `svcs -xv` limpo e audite logs em `/var/svc/log/`.
4. Use snapshots ZFS (`zfs snapshot`) antes de experimentos ofensivos para rollback instantâneo.

## Mini-roteiro de verificação OmniOS

1. Confirme `uname -a`, `/etc/release` e se você está na _global zone_ ou em uma _non-global zone_ (`zonename`).
2. Liste privilégios atuais com `ppriv -e $$` e papéis RBAC com `profiles`.
3. Inspecione serviços online e falhos (`svcs -xv`).
4. Mapeie portas com `netstat -anP tcp` e interfaces com `ipadm show-addr`.
5. Audite binários customizados em `/opt` e `/opt/ooce` usando `file`, `ldd` e `elfdump`.
