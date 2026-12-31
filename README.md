# PolyCTF

Plataforma local, offline e declarativa de treinamento ofensivo e defensivo multi-sistema operacional, projetada para executar trilhas progressivas e desafios isolados (`challenge`) em máquinas virtuais, containers, jails e zones.

## Guia Rápido (1 Comando)

O único requisito obrigatório é **Python 3.11+** (somente biblioteca padrão, zero dependências `pip`).

Site oficial: <https://ctf.gabrielfrigo.dev.br>
Repositório oficial: <https://github.com/GabrielFrigo4/polyctf>

### Instalação em 1 linha (`ctf.gabrielfrigo.dev.br`)

**POSIX (Linux, FreeBSD, OpenBSD, NetBSD, illumos, macOS):**

```sh
curl -fsSL https://ctf.gabrielfrigo.dev.br/install.sh | sh
```

**Windows (PowerShell):**

```powershell
irm https://ctf.gabrielfrigo.dev.br/install.ps1 | iex
```

### Instalação Manual por SO

Qualquer POSIX (após `git clone https://github.com/GabrielFrigo4/polyctf.git`):

```sh
cd PolyCTF
./scripts/install.sh
make play
```

Dependências opcionais de VM por sistema:

Linux (Debian/Ubuntu):

```sh
sudo apt install -y python3 git qemu-system-x86 qemu-utils ovmf xorriso
```

FreeBSD (driver nativo `bhyve`):

```sh
pkg install -y python3 git bhyve-firmware xorriso
```

OpenBSD (driver nativo `vmm`):

```sh
pkg_add python3 git xorriso
```

NetBSD (`QEMU + NVMM`):

```sh
pkgin install python312 git qemu
```

macOS (`QEMU + HVF`):

```sh
brew install python git qemu xorriso
```

Windows (PowerShell, após `git clone https://github.com/GabrielFrigo4/polyctf.git`):

```powershell
cd PolyCTF
.\scripts\install.ps1
python -m polyctf web
```

Opções suportadas pelo instalador (`scripts/install.py`):

- `--check` — verifica Python 3.11+, permissões do diretório de estado e ferramentas opcionais sem modificar o disco.
- `--no-doctor` — pula a execução automática de `python3 -m polyctf doctor`.
- `--venv` — cria ou reutiliza um ambiente virtual local em `.venv/`.

## Separação Motor vs. Estado do Usuário (XDG)

O repositório do PolyCTF permanece **somente leitura** em tempo de execução — nenhum estado, log, relatório ou cache é gravado dentro da árvore Git.

| Tipo                                                                                                 | Override                                     | POSIX                                       | Windows                        |
| ---------------------------------------------------------------------------------------------------- | -------------------------------------------- | ------------------------------------------- | ------------------------------ |
| **Estado mutável** (progresso, flags, medalhas, ranks, diário, logs, relatórios, trilhas importadas) | `POLYCTF_STATE_DIR` (legado: `POLYCTF_HOME`) | `${XDG_STATE_HOME:-~/.local/state}/polyctf` | `%APPDATA%\PolyCTF`            |
| **Cache pesado** (imagens, ISOs, rootfs)                                                             | `POLYCTF_CACHE_DIR`                          | `${XDG_CACHE_HOME:-~/.cache}/polyctf`       | `%LOCALAPPDATA%\PolyCTF\cache` |

Se existir estado legado em `~/.local/share/polyctf` e o novo diretório XDG ainda não existir, o PolyCTF realiza uma **migração silenciosa única** na primeira execução.

Todos os diretórios são criados com permissão restrita `0700` em sistemas POSIX.

## Arquitetura Offline & CSP Estrita

A interface web sobe exclusivamente em loopback (`http://127.0.0.1:7331`) com cabeçalho de segurança estrito:

```text
default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'
```

- **Zero CDN e zero telemetria:** nenhum asset, fonte, script ou ícone externo é requisitado.
- **SVG vetorial local:** capas de trilha (`cover.svg`), diagramas da Academia e ilustrações de interface são renderizados inline/localmente.
- **Áudio procedural via Web Audio API:** efeitos táteis sintetizados localmente no navegador, sem arquivos MP3/WAV externos.
- **Mermaid offline:** diagramas arquiteturais e fluxogramas de trilha são renderizados sem depender de serviços externos.
- **Flags dinâmicas HMAC-SHA256:** geradas a partir de `secret.key` (`0600`) e verificadas em tempo constante.

## Catálogo Oficial dos 19 Sistemas Operacionais

Os sistemas são organizados em três papéis explícitos (`OS_ROLE_CATALOG`):

| Papel                           | Quantidade | Sistemas                                                                                                                                                                                                                                                                                            |
| ------------------------------- | ---------: | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Global** (AttackBox e Alvo)   |         13 | Windows Server 2025 (`windows`), Ubuntu 26.04 LTS (`ubuntu`), Debian 13 (`debian`), Devuan 6 (`devuan`), Alpine Linux (`alpine`), Rocky Linux 10 (`rocky`), FreeBSD (`freebsd`), OpenBSD (`openbsd`), NetBSD (`netbsd`), illumos / OmniOS (`omnios`) e 3 perfis globais estendidos do catálogo v1.0 |
| **AttackBox-only**              |          1 | Kali Linux headless (`kali`)                                                                                                                                                                                                                                                                        |
| **Target-only** (Cloud Moderna) |          5 | Amazon Linux 2023 (`amazonlinux`), Oracle Linux (`oraclelinux`), Azure Linux 4.0 (`azurelinux`), Flatcar Container Linux (`flatcar`), Talos Linux (`talos`)                                                                                                                                         |

**Runtimes suportados:** `any`, `vm` (QEMU com KVM/WHPX/HVF/NVMM, bhyve, vmm - sem fallback silencioso para TCG), `container`, `incus`, `lxc`, `podman`, `docker`, `jail`, `jail-linux`, `zone` e `zone-lx`.

### Classes de Hosts Suportados

| Classe                               | Uso Recomendado                                    | Sistemas Operacionais                              |
| ------------------------------------ | -------------------------------------------------- | -------------------------------------------------- |
| **Classe 1 (Hardware / Bare-Metal)** | Uso direto em hardware físico com suporte completo | `Windows`, `Linux`, `FreeBSD`                      |
| **Classe 2 (VM-Only / Referência)**  | Uso apenas em VM ou referência técnica             | `macOS` (`darwin`), `OpenBSD`, `NetBSD`, `illumos` |

## Matriz `[target.constraints]` e Detector Nativo de CPU ISA

Cada trilha pode declarar restrições de hardware e sistema em `[target.constraints]` dentro de `track.toml`:

| Campo      | Descrição                                             | Exemplos                                                                                                            |
| ---------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `families` | Famílias de SO compatíveis com o desafio              | `["linux"]`, `["freebsd", "openbsd", "netbsd"]`, `["illumos"]`, `["windows"]`                                       |
| `init`     | Sistema de inicialização requerido pelo cenário       | `"systemd"`, `"openrc"`, `"bsdinit"`, `"smf"`, `"any"`                                                              |
| `min_isa`  | Nível mínimo de conjunto de instruções da CPU do host | `"x86-64-v1"`, `"x86-64-v2"`, `"x86-64-v3"`, `"x86-64-v4"`, `"arm64"`, `"riscv64"`, `"rva20"`, `"rva22"`, `"rva23"` |

O detector nativo de CPU ISA inspeciona as flags do processador no host (Linux `/proc/cpuinfo`, BSD `sysctl`/identd, Windows e macOS) para evitar falhas silenciosas ao subir binários compilados com instruções ausentes no host:

- **x86-64:** `x86-64-v1` (baseline), `x86-64-v2` (SSE4.2/POPCNT), `x86-64-v3` (AVX2/BMI2/FMA), `x86-64-v4` (AVX-512).
- **ARM:** `arm64` (AArch64).
- **RISC-V:** `riscv64` e perfis `rva20`, `rva21`, `rva22`, `rva23`.

## Taxonomia Atômica (PT-BR)

Cada trilha descreve sua origem e perfil operacional usando quatro eixos independentes:

| Eixo           | Valores canônicos                                                            | Significado                                                                                       |
| -------------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `hosting`      | `vps`, `cloud`, `paas`, `shared`, `homelab`                                  | Onde o serviço alvo roda (VPS, Nuvem, PaaS, Hospedagem Compartilhada, Laboratório Local)          |
| `craft`        | `ai-vibe`, `ai-assisted`, `handcrafted-dev`, `artisan-sec`, `enterprise-sec` | Como a base foi construída e endurecida                                                           |
| `lifecycle`    | `pet`, `cattle`, `drifted`                                                   | Ciclo de vida da infraestrutura (Servidor Persistente, Instância Efêmera, Configuração com Drift) |
| `stack_family` | Ex.: `c`, `web`, `script`, `systems`, `cloud`, `bsd`, `windows`              | Família tecnológica principal da trilha                                                           |

As dificuldades padronizadas são: `sandbox`, `tutorial`, `easy` (Fácil), `medium` (Médio) e `hard` (Difícil).

## Estrutura de uma Trilha

Trilhas e desafios são pacotes declarativos armazenados em `tracks/<id>/` e também importáveis via `.polyctf.zip` / `.tar.*`:

```text
tracks/<id>/
├── track.toml              # Metadados, [service], [target.constraints] e níveis
├── cover.svg               # Capa vetorial local (zero CDN)
├── intro.md                # Briefing inicial da operação
├── dossier.md              # Dossiê pré-invasão (in-universe)
├── almanac.md              # Almanaque técnico sem spoilers (ou diretório multi-volume)
├── writeup.md              # Resolução comentada (desbloqueável após solve)
├── tutorial/
│   ├── level-1.md          # Passo a passo guiado do nível 1
│   └── level-2.md          # Passo a passo guiado do nível 2
├── leaks/                  # Artefatos vazados somente leitura
└── verify.py               # Verificador automatizado de solubilidade
```

Campos principais no `track.toml`:

- `[service]`: definição do serviço exposto pelo alvo (protocolo, porta, entrypoint e metadados de execução).
- `[target.constraints]`: `families`, `init` e `min_isa` para compatibilidade garantida com o host.

## Comandos Principais

| Comando                          | Descrição                                                                              |
| -------------------------------- | -------------------------------------------------------------------------------------- |
| `python3 -m polyctf doctor`      | Diagnostica hipervisor, acelerador, containers e diretório de dados                    |
| `python3 -m polyctf web`         | Inicia a Web UI local em `http://127.0.0.1:7331` (foreground)                          |
| `make play`                      | Sobe a Web UI em segundo plano e abre o navegador                                      |
| `make status` / `make stop`      | Consulta ou encerra o servidor em segundo plano                                        |
| `python3 -m polyctf track list`  | Lista todas as trilhas descobertas (suporta `--section`, `--mode`, `--os`, `--json`)   |
| `python3 -m polyctf verify <id>` | Executa o verificador automatizado (`verify.py`) da trilha                             |
| `python3 -m polyctf clean`       | Remove logs, artefatos temporários e caches (preserva progresso e trilhas)             |
| `python3 -m polyctf distclean`   | Apaga completamente `POLYCTF_STATE_DIR` e caches (use `--yes` ou `--force` sem prompt) |
| `make check`                     | Valida sintaxe de scripts POSIX (`sh -n`) e AST Python                                 |
| `make test`                      | Executa toda a suíte de testes unitários e doctests                                    |
| `make audit`                     | Executa a suíte canônica de auditoria estática                                         |
| `make ci`                        | Roda o pipeline completo local (`check`, `test`, `audit`, `lint`)                      |

## Troubleshooting

### Linux / FreeBSD / OpenBSD / NetBSD / illumos

- **Permissões do diretório de dados:** se o instalador alertar sobre permissões abertas, ajuste com `chmod 700 ~/.local/share/polyctf` (ou o caminho de `$POLYCTF_HOME`).
- **Acesso a `/dev/kvm` ou `bhyve`:** no Linux, adicione seu usuário ao grupo `kvm` e reabra a sessão; no FreeBSD, confirme o carregamento do módulo `vmm` (`kldstat | grep vmm`).
- **Sem acelerador de hardware:** o PolyCTF não faz fallback silencioso para TCG; verifique a virtualização na BIOS/UEFI ou use um perfil de container (`incus`, `jail`, `zone`) quando disponível.

### Windows

- **Python não encontrado:** instale Python 3.11+ via `winget install Python.Python.3.12` e garanta que `py -3` ou `python` esteja no `PATH`.
- **Execução do script PowerShell bloqueada:** rode pontualmente com `powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1`.
- **Hipervisor:** habilite o Windows Hypervisor Platform (`WHPX`) e adicione o usuário ao grupo `Hyper-V Administrators` para evitar elevação manual constante.

### Portas Ocupadas e ISA Incompatível

- **Porta `7331` em uso:** verifique se há uma instância ativa com `python3 -m polyctf web --status` ou `make stop`; alternativamente, passe `--port <porta>` (`python3 -m polyctf web --port 8765`).
- **ISA incompatível (`min_isa`):** trilhas que exigem `x86-64-v3`/`v4` ou `rva22`/`rva23` podem não executar nativamente em CPUs antigas. Consulte o campo `min_isa` da trilha ou `python3 -m polyctf doctor --json` para conferir o nível suportado pelo seu host.

## Evolução & Parking Lot

Ideias fora do backlog imediato estão registradas em [FUTURE.md](FUTURE.md), incluindo:

- **Operador HQ local (Gemma/Ollama):** assistente in-game opcional e offline para briefing, pistas progressivas e revisão pós-missão.
- **Integração Antigravity CLI:** orquestração assistida de laboratórios, validação de cenários e fluxos de estudo via linha de comando.
- **Criador Visual de Trilhas e Desafios na interface web:** editor visual guiado para montar `track.toml`, níveis, artefatos vazados, capa SVG, dossiê, Almanaque e verificadores sem editar arquivos manualmente.
- **Internacionalização (i18n):** suporte multilíngue para trilhas, manuais e interface web.

## Referências e Inspiração

Construído com foco em rigor de sistemas operacionais, segurança prática e didática inspirada em criadores técnicos como **Low Level** (anteriormente _Low Level Learning_).
