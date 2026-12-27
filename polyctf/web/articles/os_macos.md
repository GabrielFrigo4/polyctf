# macOS: Arquitetura, Host Suportado e Exclusão como Guest

O macOS ocupa um papel específico e honesto no PolyCTF: ele é um **host suportado** para executar laboratórios, mas **não é um alvo/guest** distribuído nas trilhas do projeto. Entender sua arquitetura interna ajuda tanto quem opera o PolyCTF a partir de um Mac quanto quem precisa distinguir o que é BSD aberto do que é proprietário da Apple.

## 1. Arquitetura técnica

- **Kernel XNU híbrido:** combina o microkernel **Mach** (agendamento, IPC via Mach ports, memória virtual e segurança de tarefas) com um subsistema **BSD** (POSIX, rede, VFS, processos e permissões). Em cima dessa base, o **I/O Kit** oferece drivers orientados a objeto em C++.
- **Armazenamento (APFS):** o Apple File System usa _copy-on-write_, snapshots atômicos, criptografia nativa por volume e separação entre **Sealed System Volume (SSV)** (somente leitura e assinado criptograficamente) e volume de dados gravável (`/System/Volumes/Data`).
- **Init e serviços (`launchd`):** substitui inits tradicionais e unifica daemons de sistema, agentes de sessão, _socket activation_ e agendamentos via plists em `/Library/LaunchDaemons`, `/Library/LaunchAgents` e `/System/Library/LaunchDaemons`.
- **Modelo de segurança (SIP, Gatekeeper e TCC):**
    - **System Integrity Protection (SIP):** restringe modificações em diretórios críticos e anexação de debuggers mesmo para `root`.
    - **Gatekeeper e notarização:** validam assinaturas de binários e metadados de quarentena (`com.apple.quarantine`).
    - **TCC (_Transparency, Consent, and Control_):** exige permissão explícita para acesso a câmera, microfone, pastas pessoais e gravação de tela.
- **Formato executável Mach-O:** diferente de `ELF` (Linux/BSD/illumos) e `PE` (Windows), binários macOS usam **Mach-O**, frequentemente _universal/fat binaries_ contendo slices `x86_64` e `arm64` no mesmo arquivo.
- **Userland e pacotes:** a base POSIX/BSD é complementada pelo **Homebrew** (`/opt/homebrew` no Apple Silicon; `/usr/local` no Intel) para ferramentas CLI, compiladores e utilitários de segurança.
- **Apple Silicon e virtualização nativa:** em Macs arm64 (série M), o **Hypervisor.framework (HVF)** expõe aceleração de hardware sem kexts de terceiros. Ferramentas como `qemu-hvf` e `vfkit` (baseada em `Virtualization.framework`) permitem subir VMs Linux com boot rápido e baixo overhead.

```mermaid
flowchart TD
    HOST[macOS Host: Apple Silicon / Intel] --> XNU[Kernel XNU: Mach + BSD + I/O Kit]
    XNU --> HVF[Hypervisor.framework / Virtualization.framework]
    HVF --> VM1[qemu-hvf / vfkit: Guests Linux, BSD, illumos]
    HVF --> OCI[Podman / Docker: VM Linux leve para conteineres]
    XNU -.-> NO[Sem guest macOS redistribuivel por EULA]
```

## 2. Por que o macOS é um host suportado

O PolyCTF suporta macOS como estação de execução porque os backends necessários operam nativamente sobre as APIs oficiais da Apple:

- **VMs aceleradas:** `qemu-hvf` (`-accel hvf`) e `vfkit` entregam virtualização nativa de hardware para guests compatíveis com a arquitetura do host.
- **Contêineres:** `podman` e `docker` operam via VM Linux leve gerenciada pelo runtime local, mantendo compatibilidade com laboratórios baseados em imagem OCI.
- **Isolamento de rede local:** todo o bind do orquestrador e dos alvos permanece em `127.0.0.1`, respeitando o firewall do macOS sem exigir exposição na rede Wi-Fi.

## 3. Comandos de diagnóstico no host macOS

```sh
# 1. Versao, arquitetura e suporte a virtualizacao HVF
sw_vers
uname -m
sysctl -n kern.hv_support

# 2. Verificar ferramentas de VM, conteiner e diagnostico
for tool in qemu-system-aarch64 qemu-system-x86_64 vfkit podman docker python3 curl; do
    command -v "$tool" >/dev/null 2>&1 && printf 'OK   %s\n' "$tool" || printf 'MISS %s\n' "$tool"
done

# 3. Verificar status do SIP e Gatekeeper
csrutil status
spctl --status

# 4. Inspecionar binario Mach-O (equivalente a ldd / readelf)
file /bin/ls
otool -L /bin/ls | head -n 15

# 5. Conferir portas em escuta no host
lsof -nP -iTCP -sTCP:LISTEN | head -n 20
```

## 4. Comparativo: macOS Host vs. Guests Unix do PolyCTF

| Recurso          | macOS (Host)               | FreeBSD / OpenBSD / NetBSD (Guests) | Linux (Guest)                  |
| ---------------- | -------------------------- | ----------------------------------- | ------------------------------ |
| Kernel           | XNU híbrido (Mach + BSD)   | Kernel monolítico BSD               | Kernel Linux                   |
| Formato binário  | Mach-O                     | ELF                                 | ELF                            |
| Inspeção de libs | `otool -L`                 | `ldd`                               | `ldd`                          |
| Init / Serviços  | `launchd` (`launchctl`)    | `rc.d` (`service` / `rcctl`)        | `systemd` / `OpenRC` / `runit` |
| Pacotes extras   | Homebrew (`/opt/homebrew`) | `pkg`, `pkg_add`, `pkgsrc`          | `apt`, `dnf`, `apk`, `pacman`  |
| Papel no PolyCTF | Host de execução           | Alvo/guest suportado                | Alvo/guest suportado           |

## 5. Por que o macOS não é um alvo/guest no PolyCTF

A ausência de guests macOS não é omissão técnica acidental; é uma decisão baseada em restrições legais e de reprodutibilidade determinística:

- **EULA da Apple:** o licenciamento do macOS restringe a instalação e a virtualização a hardware de marca Apple, inviabilizando redistribuição pública ou execução legal em hosts Linux, Windows ou BSD.
- **Ausência de imagens cloud/VM redistribuíveis:** diferentemente de Debian, Alpine, Fedora, FreeBSD, OpenBSD, NetBSD ou OmniOS, não existem imagens `qcow2`/`raw` oficiais de macOS liberadas para download automatizado e hash fixado em pipelines abertos.
- **Limites de execução simultânea:** mesmo em hardware Apple Silicon, o `Virtualization.framework` impõe limites rígidos de instâncias macOS simultâneas por host.
- **Inviabilidade de labs reproduzíveis:** empacotar, versionar e distribuir snapshots macOS em um ambiente multi-host exigiria infraestrutura proprietária e quebraria a premissa offline e aberta do PolyCTF.

## 6. Armadilhas comuns ao operar o PolyCTF no macOS

- **Misturar `arm64` nativo com imagens `x86_64`:** em Macs série M, prefira imagens `aarch64`/`arm64` sempre que disponíveis para manter aceleração nativa via HVF.
- **Usar ferramentas GNU vs. BSD padrão:** o macOS traz utilitários BSD antigos na base (`sed`, `grep`, `bash 3.2`); prefira scripts POSIX ou ferramentas do Homebrew quando necessário.
- **Esquecer o runtime do `podman machine`:** se `podman` falhar ao conectar, verifique `podman machine list` e inicie a VM Linux de suporte.
- **Confundir `otool` com `readelf`:** binários locais do macOS são Mach-O; para inspecionar um binário ELF de um desafio Linux/BSD a partir do Mac, use `llvm-readelf` ou faça a inspeção dentro da AttackBox.

## 7. Resumo tático

| Papel no PolyCTF                | Status           | Mecanismo / Motivo                                            |
| :------------------------------ | :--------------- | :------------------------------------------------------------ |
| Host de execução                | Suportado        | `qemu-hvf` (`hvf`), `vfkit`, `podman` e `docker`              |
| Guest / alvo                    | Não suportado    | Restrição de EULA Apple, sem imagens oficiais redistribuíveis |
| Alternativa de estudo BSD/POSIX | Disponível       | Guests `freebsd`, `openbsd` e `netbsd` com base Unix aberta   |
| Alternativa para estudo Mach-O  | Local / opcional | Auditoria de binários locais com `file` e `otool`             |

## 8. Mini-roteiro de prontidão no macOS

1. Confirme `kern.hv_support` igual a `1` para garantir aceleração de hardware.
2. Verifique arquitetura (`arm64` vs. `x86_64`) antes de selecionar imagens de laboratório.
3. Confirme que `python3`, `curl` e `podman`/`docker` ou `qemu` respondem no `PATH`.
4. Garanta que o orquestrador PolyCTF está escutando apenas em `127.0.0.1:7331`.
5. Use a AttackBox para rodar ferramentas específicas de auditoria ELF/Linux sem alterar o ambiente pessoal do Mac.

## Arquitetura detalhada do volume de sistema e serviços no macOS

### Separação SSV vs. Data no APFS

Desde o macOS Catalina/Big Sur, o sistema operacional monta a raiz do sistema (`/`) a partir de um snapshot assinado e somente leitura (**Sealed System Volume**). Qualquer arquivo criado pelo usuário ou ferramenta de linha de comando vive no volume `/System/Volumes/Data` (mapeado transparentemente via _firmlinks_ em `/Users`, `/Applications`, `/opt`, `/usr/local`).

### Daemons e agentes gerenciados pelo `launchd`

O `launchd` (PID 1) substitui cron, init e xinetd em um único serviço:

| Diretório                        | Escopo                                  | Contexto de execução          |
| -------------------------------- | --------------------------------------- | ----------------------------- |
| `/System/Library/LaunchDaemons/` | Daemons da Apple (protegidos por SIP)   | `root` ou usuário de sistema  |
| `/Library/LaunchDaemons/`        | Daemons de terceiros instalados no host | `root` ou usuário configurado |
| `/Library/LaunchAgents/`         | Agentes globais de sessão gráfica       | Usuário logado                |
| `~/Library/LaunchAgents/`        | Agentes específicos do usuário          | Próprio usuário               |

```sh
# Inspecionar servicos ativos registrados no launchd (somente leitura)
launchctl list | head -n 25

# Listar arquivos de configuracao de agentes/daemons de terceiros
ls -la /Library/LaunchDaemons/ ~/Library/LaunchAgents/ 2>/dev/null || true
```

## Inspeção de binários Mach-O e assinatura no host macOS

Caso você inspecione ferramentas nativas no seu próprio Mac:

```sh
# Verificar assinatura digital e entitlements de um executavel
codesign -dv --verbose=2 /bin/ls 2>&1 | head -n 15

# Verificar slices de arquitetura em binarios universais (fat binaries)
lipo -info /bin/ls

# Verificar bibliotecas dinamicas Mach-O
otool -L /bin/ls
```

## Comparativo: Virtualização Apple Silicon vs. Intel

| Aspecto                     | Mac Apple Silicon (`arm64` / série M)                       | Mac Intel (`x86_64`)                   |
| --------------------------- | ----------------------------------------------------------- | -------------------------------------- |
| API de aceleração           | `Hypervisor.framework` (`hvf`) / `Virtualization.framework` | `Hypervisor.framework` (`hvf`)         |
| Guests mais rápidos         | Imagens `aarch64` / `arm64` nativas                         | Imagens `x86_64` / `amd64` nativas     |
| Guests de outra arquitetura | Possível via emulação TCG (mais lenta)                      | Possível via emulação TCG (mais lenta) |
| Prefix do Homebrew          | `/opt/homebrew`                                             | `/usr/local`                           |

## Fluxo recomendado de uso do PolyCTF no macOS

1. Mantenha o host macOS limpo e atualizado com SIP e Gatekeeper ativos.
2. Execute o orquestrador PolyCTF localmente em `127.0.0.1:7331`.
3. Use `qemu-hvf` ou `vfkit` para subir VMs nativas da arquitetura do seu Mac (`arm64` ou `x86_64`).
4. Use `podman`/`docker` (via VM Linux gerenciada) para trilhas leves em contêiner.
5. Para estudar sistemas BSD abertos ou formatos ELF/PE, suba os guests **FreeBSD**, **OpenBSD**, **NetBSD**, **Linux** ou **omniOS** já previstos no catálogo.

## Solução rápida de problemas comuns no host macOS

| Sintoma                                | Causa provável                                   | Ação corretiva                                          |
| -------------------------------------- | ------------------------------------------------ | ------------------------------------------------------- |
| `podman: Cannot connect to Podman`     | VM Linux do Podman parada                        | Executar `podman machine start`                         |
| VM `x86_64` muito lenta em Mac série M | Emulação TCG sem HVF nativo                      | Escolher imagem `arm64`/`aarch64` quando disponível     |
| `Permission denied` ao executar script | Atributo `com.apple.quarantine` ou falta de `+x` | Conferir `ls -la` e `xattr -l` antes de liberar         |
| `readelf: command not found`           | Base macOS usa Mach-O (`otool`)                  | Usar `llvm-readelf` ou auditar ELFs dentro da AttackBox |

## Nota sobre segurança de rede local no macOS

O firewall de aplicação do macOS costuma perguntar se o interpretador (`python3`) pode aceitar conexões de entrada. Como o PolyCTF faz bind exclusivamente em `127.0.0.1`, nenhum dispositivo da sua rede Wi-Fi ou LAN consegue alcançar as portas do laboratório, mantendo o isolamento offline mesmo em redes públicas.

## Checklist de encerramento no macOS

1. Pare o servidor local PolyCTF e qualquer VM iniciada via `qemu-hvf` ou `vfkit`.
2. Se não estiver usando contêineres, encerre a VM utilitária com `podman machine stop` para liberar memória.
3. Confirme com `lsof -nP -iTCP -sTCP:LISTEN` que não restaram listeners de laboratório abertos.
4. Preserve apenas os arquivos de progresso local e snapshots limpos para a próxima sessão.
