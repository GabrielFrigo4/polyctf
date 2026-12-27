# Windows 11 e Windows Server no PolyCTF

O Windows ocupa a primeira posição da ordem canônica do PolyCTF (**Windows -> Linux -> FreeBSD -> OpenBSD -> NetBSD -> illumos**). Sua arquitetura NT, cadeia de bibliotecas dinâmicas, gerenciador de serviços SCM e modelo de permissões baseado em ACLs/SIDs exigem raciocínio distinto do ecossistema POSIX.

## Arquitetura essencial

- **Kernel NT (`ntoskrnl.exe`):** modelo híbrido que separa o executivo do kernel (gerência de objetos, memória virtual, segurança por tokens, I/O) da camada de API de usuário (subsistema Win32).
- **Cadeia de 3 DLLs para syscalls:** programas C/C++ passam por `ucrtbase.dll` (runtime C) -> `kernel32.dll` / `kernelbase.dll` (API Win32) -> `ntdll.dll` (stub de syscall) antes de cruzar para Ring 0.
- **SCM (Service Control Manager):** equivalente corporativo aos gerenciadores de serviços Unix (`services.msc`, `sc.exe`), armazenado em `HKLM\SYSTEM\CurrentControlSet\Services\*`.
- **Win32, NTFS e PowerShell:** permissões dependem de **ACLs** (_Access Control Lists_), **SIDs** (_Security Identifiers_) e níveis de integridade em vez de bits octais `rwx`.
- **Virtualização no host:** no Windows 11 Home e Pro, o **WHPX** (_Windows Hypervisor Platform_ via `WinHvPlatform.dll`) permite acelerar o QEMU por hardware; no Pro, Enterprise e Server, Hyper-V e WSL2 ampliam as opções de integração.

```mermaid
flowchart TD
    APP[Executavel PE C/C++ em Ring 3] --> UCRT[1. ucrtbase.dll: Runtime C]
    UCRT --> K32[2. kernel32.dll / kernelbase.dll: Win32]
    K32 --> NTDLL[3. ntdll.dll: Stub de Syscall]
    NTDLL --> NT[ntoskrnl.exe em Ring 0]
```

## Modelo de segurança Windows: Tokens, SIDs e Integridade

Diferentemente do modelo Unix baseado apenas em `UID`/`GID`, cada processo Windows carrega um **Access Token** contendo:

| Componente do token | Função prática                 | Exemplo de auditoria                         |
| ------------------- | ------------------------------ | -------------------------------------------- |
| User SID            | Identidade da conta            | `S-1-5-21-...-1001`                          |
| Group SIDs          | Grupos locais e de domínio     | `Administrators`, `Users`                    |
| Privileges          | Capacidades especiais do token | `SeImpersonatePrivilege`, `SeDebugPrivilege` |
| Integrity Level     | Nível de confiança do processo | `Low`, `Medium`, `High`, `System`            |

Um administrador com **UAC** (_User Account Control_) ativo opera com um token filtrado de nível `Medium` na sessão comum e só eleva para `High` após consentimento.

## Permissões NTFS vs. Unix octal

| Conceito          | Unix (POSIX)               | Windows (NTFS)                                      |
| ----------------- | -------------------------- | --------------------------------------------------- |
| Sujeito           | Dono, grupo, outros        | SIDs arbitrários (múltiplos usuários/grupos)        |
| Negação explícita | Não existe no DAC clássico | ACE `Deny` sobrepõe qualquer `Allow`                |
| Herança           | Manual ou via umask/SGID   | Herdada automaticamente da pasta pai (salvo quebra) |
| Ferramenta CLI    | `ls -la`, `chmod`, `chown` | `icacls`, `Get-Acl`, `Set-Acl`                      |

## Comandos práticos de auditoria no Windows (PowerShell / CMD)

```powershell
# 1. Identidade, versao do SO e privilegios do token atual
systeminfo | findstr /B /C:"OS Name" /C:"OS Version" /C:"System Type"
whoami /all

# 2. Listar servicos ativos fora de C:\Windows (foco de auditoria)
Get-CimInstance Win32_Service |
  Where-Object { $_.State -eq "Running" -and $_.PathName -notmatch "C:\\Windows" } |
  Select-Object Name,StartName,PathName |
  Format-Table -AutoSize

# 3. Inspecionar configuracao e ACL de um servico ou diretorio
sc.exe qc wuauserv
icacls C:\ProgramData

# 4. Verificar portas TCP em escuta e PIDs proprietarios
Get-NetTCPConnection -State Listen |
  Select-Object LocalAddress,LocalPort,OwningProcess |
  Sort-Object LocalPort

# 5. Conferir aceleracao WHPX e status do WSL2
Get-WindowsOptionalFeature -Online -FeatureName HypervisorPlatform -ErrorAction SilentlyContinue |
  Select-Object FeatureName,State
wsl --status
```

## Papel ofensivo e defensivo

- **Defensivo:** configurar AppContainer, níveis de integridade baixos, `CFG` (_Control Flow Guard_), `DEP`, `ASLR`, `ACG` (_Arbitrary Code Guard_), menor privilégio em tokens de serviço e auditoria contínua de caminhos/ACLs do SCM.
- **Ofensivo / Auditoria:** inspecionar `whoami /priv`, permissões NTFS graváveis por usuários comuns em diretórios de serviço, _unquoted service paths_ (caminhos com espaço sem aspas), variáveis de ambiente (`PATH`), tarefas agendadas (`schtasks`) e formato executável `PE` (_Portable Executable_).

## Armadilhas comuns para quem vem do Linux

- **Procurar `chmod`, `fork()` ou `/etc`:** no Windows, processos nascem com `CreateProcess` (não `fork`), permissões seguem ACLs NTFS e configurações residem em `%ProgramData%`, `%AppData%` ou no Registro.
- **Ignorar case-insensitivity:** caminhos como `Config.json` e `config.json` referenciam o mesmo arquivo no NTFS padrão.
- **Assumir que `curl` no PowerShell antigo é o binário nativo:** sempre prefira `curl.exe` para evitar conflito com alias de `Invoke-WebRequest`.
- **Confiar apenas em `Administrator` sem checar `Integrity Level`:** um processo em `Medium` não consegue injetar em `High` ou editar chaves protegidas de `HKLM`.

## Contramedidas essenciais para serviços Windows

1. Execute serviços customizados sob contas de serviço dedicadas (_Virtual Service Account_ / `gMSA`), nunca como `LocalSystem` quando não for estritamente necessário.
2. Coloque sempre aspas no `PathName` de todo serviço SCM cujo caminho contenha espaços.
3. Restrinja ACLs de diretórios de binários, scripts e configs em `C:\Program Files` e `%ProgramData%` para impedir gravação por `Users` ou `Authenticated Users`.
4. Compile binários nativos PE com `/GS /DYNAMICBASE /NXCOMPAT /guard:cf` e valide com `dumpbin /headers`.

## Mini-roteiro de verificação Windows

1. Execute `whoami /all` e registre grupos, SIDs, nível de integridade e privilégios habilitados.
2. Mapeie portas em escuta (`Get-NetTCPConnection -State Listen`) e associe cada PID ao seu executável.
3. Audite serviços customizados e tarefas agendadas (`Get-ScheduledTask`) em busca de caminhos sem aspas ou pastas graváveis.
4. Confira ACLs com `icacls` nos diretórios de dados e logs da aplicação alvo.
5. Para binários nativos PE, audite `DEP`, `ASLR`, `CFG` e `/GS` usando `dumpbin`.
