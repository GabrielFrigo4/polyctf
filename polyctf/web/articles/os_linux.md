# Famílias Linux no PolyCTF

Em vez de acumular dezenas de distribuições quase idênticas, o PolyCTF seleciona **18 distribuições Linux** organizadas em **6 grupos técnicos distintos**. Cada distribuição existe no catálogo porque cobre uma combinação real e didaticamente relevante de `libc`, sistema de `init`, empacotamento, políticas MAC ou modelo de imutabilidade.

## Visão estrutural dos 6 grupos

```mermaid
flowchart TD
    L[Kernel Linux: 18 Distros em 6 Grupos] --> G1[1. Base Debian + Ofensiva: Debian, Ubuntu, Devuan, Kali]
    L --> G2[2. RHEL + Nuvem: Fedora, Rocky, Alma, Oracle, AL2023, Azure]
    L --> G3[3. Rolling + Init: Arch, Artix]
    L --> G4[4. musl + Alternativo: Alpine, Chimera]
    L --> G5[5. Source + Simples: Gentoo, Void]
    L --> G6[6. Imutavel / API: Flatcar, Talos]
```

## Matriz técnica resumida

| Grupo              | Distribuições                              | `libc` típica    | `init` típico                        | Pacotes            | Defesa / Diferencial                            |
| ------------------ | ------------------------------------------ | ---------------- | ------------------------------------ | ------------------ | ----------------------------------------------- |
| 1. Debian          | Debian, Ubuntu, Devuan, Kali               | `glibc`          | `systemd` / `OpenRC` / `runit`       | `apt`/`dpkg`       | AppArmor (Ubuntu), sem systemd (Devuan)         |
| 2. RHEL / Cloud    | Fedora, Rocky, Alma, Oracle, AL2023, Azure | `glibc`          | `systemd`                            | `dnf`/`rpm`/`tdnf` | SELinux enforcing, UEK, runtime cloud           |
| 3. Rolling         | Arch, Artix                                | `glibc`          | `systemd` / `OpenRC`/`runit`/`dinit` | `pacman`           | Toolchains e kernels recentes                   |
| 4. `musl`          | Alpine, Chimera                            | `musl`           | `OpenRC` / `dinit`                   | `apk`              | Minimalismo, `mallocng`, userland BSD (Chimera) |
| 5. Source / Indep. | Gentoo, Void                               | `glibc` / `musl` | `OpenRC`/`runit`                     | `Portage` / `xbps` | Hardening via USE flags, simplicidade           |
| 6. Imutável        | Flatcar, Talos                             | `glibc` / enxuta | `systemd` / API                      | Atualização A/B    | `/usr` RO, zero SSH/shell (Talos)               |

## 1. Base Debian e segurança ofensiva

- **Debian:** referência histórica de estabilidade, reprodutibilidade e empacotamento `dpkg`/`apt`. Ideal como baseline previsível para servidores web, bancos de dados e serviços de rede.
- **Ubuntu:** padrão LTS amplamente implantado em servidores e nuvem, com **AppArmor** ativo por padrão confinando daemons como Nginx, PostgreSQL e libvirt.
- **Devuan:** compatibilidade direta com pacotes Debian sem `systemd`, permitindo estudar `SysVinit`, `OpenRC` e `runit` mantendo a mesma árvore de pacotes `.deb`.
- **Kali Linux:** AttackBox pronta com suíte ofensiva, forense e análise de rede pré-configurada.

Pontos de atenção na auditoria do grupo Debian:

- Perfis AppArmor vivem em `/etc/apparmor.d/` e podem ser inspecionados com `aa-status`.
- Configurações Apache/Nginx costumam usar o padrão `sites-available/` -> `sites-enabled/`.
- `/bin/sh` é `dash` (POSIX estrito), não `bash`.

## 2. Ecossistema RHEL e nuvem enterprise

- **Fedora:** upstream de kernel recente, `cgroups v2` e políticas **SELinux** modernas antes de chegarem ao mundo enterprise.
- **Rocky Linux e AlmaLinux:** reconstruções binárias compatíveis com RHEL para cenários de produção com `SELinux enforcing`.
- **Oracle Linux:** alternativa enterprise com kernel próprio (`UEK`) e atualização sem reinício (`Ksplice`).
- **Amazon Linux 2023:** runtime opinativo AWS com repositórios versionados e integração voltada à nuvem.
- **Azure Linux:** base cloud minimalista da Microsoft (antigo CBL-Mariner) com gerenciador `tdnf`.

Pontos de atenção na auditoria do grupo RHEL:

- Antes de concluir que um serviço falhou por permissão octal, confira `getenforce` e rótulos com `ls -Z` / `ps -Z`.
- Negativas SELinux (_AVC denials_) aparecem nos logs de auditoria (`ausearch -m AVC` ou `journalctl`).
- O grupo administrativo padrão costuma ser `wheel` (não `sudo`).

## 3. Rolling e escolha de init

- **Arch Linux:** base rolling próxima ao upstream, ótima para estudar toolchains, kernels e mitigações mais recentes sem esperar ciclos anuais.
- **Artix Linux:** ergonomia `pacman` do Arch combinada à escolha explícita de `OpenRC`, `runit` ou `dinit` no lugar de `systemd`.

## 4. Ecossistema `musl` e toolchain alternativa

- **Alpine Linux:** `musl` + `BusyBox` + `OpenRC` + `apk`, padrão de contêineres enxutos. Muito útil para estudar diferenças entre `mallocng` e `ptmalloc2`, além do tamanho reduzido de pilha em threads (128 KB).
- **Chimera Linux:** combinação singular de kernel Linux com **userland FreeBSD**, compilador **LLVM/Clang**, `musl` e `dinit`. Quebra a suposição de que todo Linux usa GNU coreutils + GCC + `glibc`.

## 5. Source e simplicidade independente

- **Gentoo:** meta-distribuição baseada em código-fonte (`Portage`), ideal para testar hardening seletivo via `USE flags`, `CFLAGS`, `LDFLAGS` e perfis _hardened_.
- **Void Linux:** distribuição independente leve com `runit`, gerenciador `xbps` e imagens oficiais tanto em `glibc` quanto em `musl`.

## 6. Sistemas imutáveis e nativos de contêiner

- **Flatcar Container Linux:** `/usr` somente leitura e atualizações atômicas A/B com rollback automático, reduzindo persistência simples de modificações em disco.
- **Talos Linux:** projetado exclusivamente para Kubernetes, com **zero SSH**, **zero shell local** e gerenciamento integral via API `gRPC/mTLS`.

## Comandos práticos de identificação e auditoria Linux

O bloco abaixo funciona na maioria das 18 distribuições, degradando de forma segura quando uma ferramenta não está presente:

```sh
# 1. Identificar distro, kernel e arquitetura
uname -srm
. /etc/os-release 2>/dev/null && printf '%s (%s)\n' "$PRETTY_NAME" "${ID:-unknown}"

# 2. Detectar init ativo (PID 1) e libc
ps -p 1 -o comm= 2>/dev/null || cat /proc/1/comm
ldd --version 2>&1 | head -n 1

# 3. Checar MAC (SELinux / AppArmor) e namespaces/seccomp
getenforce 2>/dev/null || true
aa-status 2>/dev/null | head -n 10 || true
grep -E "Seccomp|NoNewPrivs|CapEff" /proc/self/status

# 4. Verificar ASLR e restricoes de kernel
cat /proc/sys/kernel/randomize_va_space 2>/dev/null || true
cat /proc/sys/kernel/kptr_restrict 2>/dev/null || true
cat /proc/sys/kernel/dmesg_restrict 2>/dev/null || true
cat /proc/sys/kernel/yama/ptrace_scope 2>/dev/null || true

# 5. Portas TCP em escuta e capabilities em arquivos
ss -tlnp 2>/dev/null || netstat -tlnp 2>/dev/null || true
getcap -r /usr /bin /sbin 2>/dev/null | head -n 20 || true
```

## Diferenças de gerenciamento de serviços por `init`

| Sistema de `init` | Listar serviços ativos                                | Inspecionar / reiniciar serviço                    |
| ----------------- | ----------------------------------------------------- | -------------------------------------------------- |
| `systemd`         | `systemctl list-units --type=service --state=running` | `systemctl status svc` / `systemctl restart svc`   |
| `OpenRC`          | `rc-status`                                           | `rc-service svc status` / `rc-service svc restart` |
| `runit`           | `sv status /var/service/*`                            | `sv restart svc`                                   |
| `dinit`           | `dinitctl list`                                       | `dinitctl status svc` / `dinitctl restart svc`     |

## Armadilhas comuns no ecossistema Linux

- **Confundir `glibc` e `musl`:** um binário dinâmico compilado em Debian/Ubuntu não roda em Alpine sem camada de compatibilidade, e técnicas de heap de `ptmalloc2` não se aplicam a `mallocng`.
- **Assumir que todo Linux tem `systemd`:** em Devuan, Alpine, Void, Artix ou Chimera, `systemctl` não existe.
- **Esquecer `getcap` ao auditar escalação local:** um binário pode não ter bit `SUID` (`4000`) e ainda carregar _capabilities_ poderosas como `cap_setuid+ep` ou `cap_dac_read_search+ep`.
- **Ignorar BusyBox:** no Alpine, muitos comandos (`grep`, `find`, `ps`, `awk`) são symlinks para BusyBox com conjunto reduzido de flags em relação ao GNU.
- **Subestimar sistemas imutáveis:** em Flatcar e Talos, não existe o fluxo tradicional de editar `/usr` ou entrar por SSH para instalar pacotes no host.

## Por que outras distros populares ficaram de fora

- **Linux Mint e Pop!\_OS:** redundantes em laboratório; compartilham base técnica e modelo de segurança de Ubuntu/Debian com foco principal em ergonomia de desktop.
- **openSUSE:** não introduz uma fronteira técnica distinta que já não esteja representada por Debian/Ubuntu (AppArmor) e família RHEL (SELinux).
- **NixOS:** modelo declarativo poderoso, mas com curva e complexidade de runtime desproporcionais para desafios CTF onde o foco é auditoria de serviços, permissões e memória.
- **Slackware:** valor histórico inegável, mas redundante para fins de segurança prática frente a Devuan, Void e Gentoo.
- **Qubes OS:** arquitetura baseada em Xen/VMs de desktop que exige virtualização aninhada pesada, inviável como alvo ou contêiner padrão em labs locais.

## Contramedidas transversais em qualquer Linux

1. Mantenha `kernel.randomize_va_space=2`, `kptr_restrict>=1`, `dmesg_restrict=1` e `yama.ptrace_scope>=1`.
2. Use `SELinux enforcing` ou `AppArmor enforce` em vez de desabilitar a camada MAC.
3. Combine usuário de serviço dedicado com `NoNewPrivileges`, `ProtectSystem=strict` e `seccomp` quando o `init` suportar.
4. Prefira imagens minimalistas (como Alpine ou distroless/imutáveis) para reduzir ferramentas disponíveis após comprometimento.

## Mini-roteiro de triagem Linux

1. Leia `/etc/os-release` e `uname -srm`.
2. Identifique PID 1 (`systemd`, `OpenRC`, `runit`, `dinit`) e a `libc` (`glibc` vs. `musl`).
3. Confira políticas MAC (`getenforce`, `aa-status`) e parâmetros `/proc/sys/kernel/*`.
4. Audite `ss -tlnp`, `SUID`/`SGID` e `getcap`.
5. Adapte comandos e hipóteses de exploração ao grupo exato encontrado entre os 6 grupos.

## Comparativo rápido de comandos por família de distro Linux

| Tarefa            | Debian / Ubuntu / Kali | Fedora / Rocky / Alma / Oracle | Arch / Artix               | Alpine              | Void                     |
| ----------------- | ---------------------- | ------------------------------ | -------------------------- | ------------------- | ------------------------ |
| Instalar pacote   | `apt install`          | `dnf install`                  | `pacman -S`                | `apk add`           | `xbps-install`           |
| Listar instalados | `dpkg -l`              | `rpm -qa`                      | `pacman -Q`                | `apk info`          | `xbps-query -l`          |
| Checar serviço    | `systemctl status`     | `systemctl status`             | `systemctl` / `rc-service` | `rc-service`        | `sv status`              |
| Ver logs recentes | `journalctl -n 50`     | `journalctl -n 50`             | `journalctl` / `/var/log`  | `/var/log/messages` | `svlogtail` / `/var/log` |
| MAC padrão        | AppArmor (Ubuntu)      | SELinux enforcing              | Opcional                   | Namespaces/seccomp  | Opcional                 |

## Mapa de arquivos de auditoria essenciais no Linux

Independentemente da distribuição, alguns arquivos de `/proc` e `/etc` respondem rápido às perguntas mais importantes da Camada 3:

- `/etc/os-release`: nome oficial, versão e `ID` da distribuição.
- `/proc/1/comm`: revela o verdadeiro PID 1 (`systemd`, `init`, `runit`, `dinit`).
- `/proc/self/status`: mostra `Uid`, `Gid`, `CapEff`, `NoNewPrivs` e `Seccomp`.
- `/proc/self/mounts`: lista sistemas de arquivos montados e flags (`ro`, `nosuid`, `noexec`, `nodev`).
- `/proc/net/tcp`: mostra sockets TCP abertos mesmo em contêineres minimalistas sem `ss` ou `netstat` instalado.

```sh
# Exemplo de inspecao ultra-minima sem depender de ss, netstat ou ps
cat /proc/1/comm
grep -E "Uid:|Gid:|NoNewPrivs:|Seccomp:|CapEff:" /proc/self/status
cat /proc/self/mounts | grep -E " (ro|nosuid|noexec)" | head -n 15
```

## Caso de borda: contêineres `distroless` e Alpine/BusyBox

Em imagens minimalistas de produção ou desafios CTF endurecidos:

- Pode não existir `/bin/bash`, `curl`, `python3`, `ss` ou `find` completo.
- Use builtins POSIX (`printf`, `read`, `while`) e leia diretamente `/proc/*` quando ferramentas externas estiverem ausentes.
- Lembre-se de que **mount flags** como `noexec` em `/tmp` e `/dev/shm` impedem executar binários gravados diretamente nesses diretórios.
- Em imagens baseadas em `musl` (Alpine, Chimera, Void-musl), confirme o interpretador ELF com `file ./binario` antes de copiar executáveis compilados em outro Linux.

## Critérios de seleção de distro no PolyCTF

Quando você escolhe um alvo Linux para treinar uma habilidade específica:

1. **AppArmor + configuração real de servidor web:** prefira `Ubuntu` ou `Debian`.
2. **SELinux enforcing + rótulos de contexto (`ls -Z`):** prefira `Fedora`, `Rocky Linux` ou `AlmaLinux`.
3. **Diferenças de `init` (sem `systemd`):** prefira `Devuan`, `Artix` ou `Void`.
4. **Minimalismo `musl` + `mallocng` + `BusyBox`:** prefira `Alpine` ou `Chimera` (userland BSD + Clang).
5. **Endurecimento de compilação em fonte:** prefira `Gentoo`.
6. **Superfície imutável e operação sem SSH:** prefira `Flatcar` ou `Talos`.

## Exemplo prático de checagem de flags de montagem e hardening

```sh
# Verificar se /tmp e /dev/shm tem protecoes noexec/nosuid/nodev
mount | grep -E " on (/tmp|/dev/shm|/var/tmp) " || true

# Verificar se ha politicas de protecao a symlinks em diretorios world-writable
cat /proc/sys/fs/protected_symlinks 2>/dev/null || true
cat /proc/sys/fs/protected_hardlinks 2>/dev/null || true
cat /proc/sys/fs/suid_dumpable 2>/dev/null || true
```

Essas flags explicam rapidamente por que técnicas clássicas de laboratório antigo (como executar scripts de `/tmp` ou criar symlinks em diretórios `1777`) falham em kernels Linux modernos.
