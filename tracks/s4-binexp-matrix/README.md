# s4-binexp-matrix (Seven Kernels)

Secao 4: matriz cross-OS de seguranca de memoria em C11 portavel nos 7 SOs (`debian`, `rocky`, `alpine`, `freebsd`, `openbsd`, `netbsd`, `omnios`).

## Fontes C11

- `src/b1_stack.c`: limites de pilha, canary e `RETGUARD`.
- `src/b2_heap.c`: ciclo de vida de heap (`ptmalloc2`, `mallocng`, `jemalloc`, `otto malloc`).
- `src/b3_format.c`: validacao de formato e comprimento.
- `src/b4_sandbox.c`: modelo conceitual de sandboxing de syscalls (`seccomp`, `Capsicum`, `pledge`/`unveil`, `RBAC`).
