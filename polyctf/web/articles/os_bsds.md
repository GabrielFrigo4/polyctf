# Família BSD no PolyCTF: FreeBSD, OpenBSD e NetBSD

Os três BSDs clássicos presentes no PolyCTF compartilham a mesma linhagem acadêmica de Berkeley, mas evoluíram filosofias distintas de segurança, isolamento e portabilidade. Em todos eles, **kernel e userland são desenvolvidos e versionados juntos na mesma árvore de código**, o que torna a administração previsível e diferencia radicalmente a experiência em relação ao Linux.

## Comparativo direto entre os três BSDs

| Dimensão               | FreeBSD                                 | OpenBSD                                  | NetBSD                                |
| ---------------------- | --------------------------------------- | ---------------------------------------- | ------------------------------------- |
| Foco principal         | Desempenho, servidores, storage e Jails | Segurança por padrão e superfície mínima | Portabilidade extrema e código enxuto |
| Hipervisor nativo      | `bhyve`                                 | `vmm` (`vmd`/`vmctl`)                    | `NVMM`                                |
| Isolamento / Sandbox   | [[Jail]] + Capsicum (`cap_enter(2)`)    | `pledge(2)` + `unveil(2)` + PrivSep      | `PaX` + `Veriexec` + `chroot`         |
| Alocador da `libc`     | `jemalloc`                              | `otto malloc`                            | `jemalloc` / base portável            |
| Pacotes de terceiros   | `pkg` / Ports (`/usr/local`)            | `pkg_add` (`/usr/local`)                 | `pkgsrc` (`/usr/pkg`)                 |
| Gerência de serviços   | `rc.d` (`service`, `sysrc`)             | `rc.d` (`rcctl`)                         | `rc.d` (`rcorder`)                    |
| Elevação de privilégio | `doas` / `sudo`                         | `doas` (na base)                         | `doas` / `sudo`                       |
| Firewall nativo        | `PF`, `ipfw`, `ipf`                     | `PF` (referência)                        | `NPF`, `PF`, `ipf`                    |
| Ferramenta ELF na base | `llvm-readelf`                          | `objdump` (sem `readelf`)                | `readelf`                             |

```mermaid
flowchart TD
    BSD[Linhagem Berkeley BSD: Base Integrada] --> FB[FreeBSD: Jail + Capsicum + ZFS + bhyve]
    BSD --> OB[OpenBSD: pledge + unveil + W^X + vmm]
    BSD --> NB[NetBSD: PaX + Veriexec + pkgsrc + NVMM]
```

## 1. FreeBSD: isolamento nativo e engenharia previsível

- **Base integrada:** configurações do sistema ficam em `/etc` (`rc.conf`), enquanto pacotes instalados via `pkg` ou Ports ficam estritamente separados em `/usr/local` e `/usr/local/etc`.
- **Isolamento e sandbox:** **Jails** ([[Jail]]) são os contêineres nativos do kernel (com pilha de rede virtual VNET opcional). **Capsicum** (`cap_enter(2)`) transforma um processo em um ambiente de capacidades estritas, impedindo abrir novos arquivos ou sockets fora dos descritores previamente cedidos.
- **Armazenamento e observabilidade:** integração madura com ZFS, DTrace e hipervisor nativo `bhyve`.
- **Alocador:** `jemalloc` na `libc` da base.
- **Contêineres OCI:** suporte moderno a Podman com runtime `ocijail` sobre Jails nativas.

Comandos essenciais no FreeBSD:

```sh
uname -srm && freebsd-version -ku
jls -v 2>/dev/null || true
sockstat -46l
service -e
pkg info | head -n 20
llvm-readelf -l /bin/ls | grep -E "GNU_STACK|GNU_RELRO"
```

## 2. OpenBSD: segurança por padrão e superfície mínima

- **Filosofia:** reduzir complexidade para facilitar auditoria contínua de código. Privilégios mínimos, `doas` na instalação base e serviços desenhados com **Privilege Separation** (monitor pequeno privilegiado + worker não privilegiado em `chroot`).
- **Mitigações e sandbox:** `W^X` estrito, `pinsyscalls` (valida a origem de memória da instrução de syscall), alocador `otto malloc`, **`pledge(2)`** (restringe categorias de syscalls) e **`unveil(2)`** (limita os caminhos visíveis no sistema de arquivos).
- **Ecossistema exportado:** origem de ferramentas centrais em qualquer ambiente moderno, como OpenSSH, PF, LibreSSL, `tmux`, `bgpd` e `doas`.
- **Cuidados na auditoria:** `httpd(8)` e outros daemons da base já sobem em `chroot` (`/var/www`) por padrão; lembrar disso evita procurar binários ou configs no lugar errado.

Comandos essenciais no OpenBSD:

```sh
uname -srm
rcctl ls started
netstat -anf inet | grep LISTEN
cat /etc/doas.conf 2>/dev/null || true
pkg_info | head -n 20
objdump -p /bin/ls | grep -E "STACK|RELRO|OPENBSD_RANDOMIZE"
```

## 3. NetBSD: portabilidade e rigor de codigo

- **Identidade:** código enxuto e altamente portável para dezenas de arquiteturas (`x86_64`, `arm64`, `riscv64` e plataformas embarcadas históricas).
- **Pacotes e boot:** utiliza `pkgsrc` (que também funciona em illumos, macOS e Linux) sob `/usr/pkg` e ordenação explícita de dependências de serviço via `rcorder`.
- **Segurança nativa:** `PaX` (MPROTECT e [[ASLR]] integrados ao kernel), `Veriexec` (integridade de executáveis por hash no kernel) e hipervisor leve `NVMM`.

Comandos essenciais no NetBSD:

```sh
uname -srm
netstat -anf inet | grep LISTEN
sysctl security.pax
pkg_info | head -n 20
readelf -l /bin/ls | grep -E "GNU_STACK|GNU_RELRO"
```

## Armadilhas comuns para quem vem do Linux

- **Procurar `/etc/shadow`:** nos BSDs, hashes de senha vivem em `/etc/master.passwd` (legível apenas por `root`); `/etc/passwd` não contém hashes.
- **Usar `sed -i` sem argumento de backup:** no BSD `sed`, a sintaxe é `sed -i '' 's/a/b/' arquivo`.
- **Procurar configurações de Nginx/Python em `/etc`:** no FreeBSD e OpenBSD ficam em `/usr/local/etc`; no NetBSD ficam em `/usr/pkg/etc`.
- **Assumir `strace`:** use `truss` no FreeBSD, `ktrace`/`kdump` no OpenBSD e `ktruss` no NetBSD.
- **Ignorar `kern.securelevel`:** em níveis altos, até `root` pode ficar impedido de alterar flags imutáveis (`schg`), carregar módulos de kernel ou modificar regras de firewall.

## Por que o DragonFly BSD ficou de fora

O **DragonFly BSD** é tecnicamente respeitável (sobretudo pelo sistema de arquivos `HAMMER2` e pelo trabalho histórico em SMP), mas ficou fora do catálogo de primeira classe do PolyCTF por criterios objetivos:

1. **Nicho muito estreito para CTF:** a maior parte dos laboratórios ofensivos e defensivos não exige peculiaridades específicas de `HAMMER2` ou da pilha LWKT.
2. **Menor ecossistema cloud e contêiner:** imagens prontas, suporte a ferramentas de auditoria e compatibilidade de pacotes são significativamente menores em comparação a FreeBSD, OpenBSD e NetBSD.
3. **Custo de manutenção sem ganho tático real:** manter mais um runtime, testes de regressão e catálogo de imagens duplicaria esforço de engenharia sem ensinar uma classe de vulnerabilidade ou mitigação ausente nos três BSDs já cobertos.

## Mini-roteiro de triagem em qualquer BSD

1. Rode `uname -srm` para saber exatamente qual BSD e versão estão ativos.
2. Verifique serviços em execução (`service -e`, `rcctl ls started` ou `/etc/rc.conf`).
3. Liste portas em escuta (`sockstat -46l` no FreeBSD; `netstat -anf inet` no OpenBSD/NetBSD).
4. Inspecione `/etc` (base) e `/usr/local/etc` ou `/usr/pkg/etc` (pacotes).
5. Verifique camadas de contenção ativas (`jls`, `kern.securelevel`, `security.pax`).

## Arquitetura de segurança em camadas nos BSDs

### FreeBSD: `Jail` + `VNET` + `Capsicum`

Em uma [[Jail]] FreeBSD com `VNET`, cada contêiner ganha sua própria pilha TCP/IP, tabela de rotas e regras de firewall (`PF`/`ipfw`), isolando completamente o tráfego de outros serviços no host. Combinado a datasets ZFS com `mountpoint` dedicado, permite snapshots e rollback em menos de um segundo.

```sh
# Exemplo de inspecao rapida de jails e datasets ZFS (read-only)
jls -n jid name ip4.addr path 2>/dev/null || true
zfs list -t filesystem 2>/dev/null | head -n 20
```

### OpenBSD: `Privilege Separation` e `syspatch`

Os daemons da base do OpenBSD (`httpd`, `relayd`, `smtpd`, `sshd`, `ntpd`) seguem o mesmo desenho: um processo pai pequeno retém o privilégio mínimo necessário e conversa por _socketpair_ com workers não privilegiados em `chroot`, protegidos por `pledge(2)` e `unveil(2)`. Atualizações de segurança da base chegam de forma simples via `syspatch`.

```sh
# Conferir nivel de seguranca do kernel e logs de pledge/violacoes
sysctl kern.securelevel
dmesg | grep -i "pledge" | tail -n 10
```

### NetBSD: `pkgsrc`, `PaX` e `Veriexec`

O NetBSD se destaca pela coerência de portabilidade: o mesmo gerenciador `pkgsrc` e as mesmas regras de `rc.d` funcionam em arquiteturas totalmente distintas. Para segurança de execução, `PaX MPROTECT` trava transições `W->X` e `PaX ASLR` randomiza regiões de memória por padrão.

```sh
# Conferir opcoes PaX ativas no kernel NetBSD
sysctl -a | grep '^security\.pax\.'
```

## Tabela de equivalência de caminhos BSD

| Recurso                    | FreeBSD              | OpenBSD              | NetBSD               |
| -------------------------- | -------------------- | -------------------- | -------------------- |
| Configuração da base       | `/etc/rc.conf`       | `/etc/rc.conf.local` | `/etc/rc.conf`       |
| Scripts de serviço da base | `/etc/rc.d/`         | `/etc/rc.d/`         | `/etc/rc.d/`         |
| Configuração de pacotes    | `/usr/local/etc/`    | `/usr/local/etc/`    | `/usr/pkg/etc/`      |
| Binários de pacotes        | `/usr/local/bin/`    | `/usr/local/bin/`    | `/usr/pkg/bin/`      |
| Logs principais            | `/var/log/messages`  | `/var/log/daemon`    | `/var/log/messages`  |
| Hashes de senha            | `/etc/master.passwd` | `/etc/master.passwd` | `/etc/master.passwd` |

## Checklist comparativo para provas e laboratórios BSD

1. Confirme qual BSD está rodando (`uname -srm`) antes de assumir nome de firewall, ferramenta ELF ou gerenciador de pacotes.
2. Nunca procure `/etc/shadow`; use permissões seguras sobre `/etc/master.passwd` (sempre `0600` `root`).
3. Em auditorias de serviços, lembre-se de conferir tanto `/etc` (base) quanto `/usr/local/etc` ou `/usr/pkg/etc` (pacotes).
4. Verifique se `pfctl`, `jls`, `security.pax` ou `kern.securelevel` explicam bloqueios observados durante o teste.
5. Ao escrever scripts de automação para BSDs, prefira `sh` POSIX puro e evite flags exclusivas do GNU.

## Resumo de seleção de BSD no laboratório

- Use **FreeBSD** para estudar [[Jail]], `VNET`, `Capsicum`, `jemalloc`, ZFS e `bhyve`.
- Use **OpenBSD** para estudar `pledge(2)`, `unveil(2)`, `pinsyscalls`, `W^X` estrito, `otto malloc`, `PF` e PrivSep.
- Use **NetBSD** para estudar `pkgsrc`, `PaX MPROTECT`/`ASLR`, `Veriexec`, `rcorder` e `NVMM`.
