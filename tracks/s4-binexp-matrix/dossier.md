# Dossiê: BinExp Matrix (S4 Cross-OS Binary Lab)

Laboratório comparativo de mitigação e exploração segura em C11 (`src/b1_stack.c` a `src/b4_sandbox.c`) atravessando os 7 sistemas operacionais: limites de stack frame, integridade de tags na heap, proteção contra format string e modelos nativos de sandbox (`seccomp`, Capsicum, `pledge`, PaX, RBAC).

## Objetivo

Validar os quatro alvos binários (`B1`–`B4`) tanto via contrato HTTP quanto pelos fontes C11 em `src/`, recuperando as flags `POLYCTF{...}`.
