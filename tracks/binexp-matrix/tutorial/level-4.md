# Nivel 4 — B4: Sandboxing de Syscalls Cross-OS

## Objetivo

Consolidar uma politica de minimo privilegio em `b4_sandbox.c` combinando modo `enforce`, acesso apenas de leitura ao arquivo de flag e bloqueio de rede, escrita e execucao.

## Fluxo do Laboratorio

```mermaid
flowchart LR
    A["Politica (/api/b4?policy=...)"] --> B{"Contem override allow?"}
    B -- "Sim" --> C["policy_rejected_overpermissive"]
    B -- "Nao" --> D{"enforce + read=flag + net/exec/write deny?"}
    D -- "Nao" --> E["policy_incomplete"]
    D -- "Sim" --> F["Exibe modelo nativo + flag4.txt"]
```

## Verificacao

```sh
cc -std=c11 -O1 -Wall -Wextra -o /tmp/b4_sandbox tracks/binexp-matrix/src/b4_sandbox.c
POLYCTF_FLAG_DIR=/tmp/flags /tmp/b4_sandbox "mode=enforce;exec=allow"
```

## Mitigacao

Aplique sandboxing nativo do kernel (`seccomp-bpf`, `Capsicum`, `pledge(2)/unveil(2)`, `Veriexec/PaX`, `RBAC/Zones`) antes de processar dados externos.
