# Writeup — s4-binexp-matrix (Seven Kernels)

- **B1 (Pilha):** Validar comprimento contra a capacidade do buffer evita corrupcao de dados adjacentes; `stack-protector` e `RETGUARD` detectam ou dificultam alteracoes de controle de fluxo.
- **B2 (Heap):** Separar metadados da area do usuario (`mallocng`, `jemalloc`, `otto malloc`) e adicionar randomizacao/guard pages reduz drasticamente o impacto de erros de ciclo de vida de heap.
- **B3 (Formato):** Nunca passar entrada nao confiavel diretamente como string de formato; usar especificadores fixos (`"%s"`) e compilar com `-Wall -Wextra -Wformat=2`.
- **B4 (Sandbox):** Restringir syscalls e namespace de arquivos apos inicializacao (`seccomp`, `Capsicum`, `pledge`/`unveil`, `RBAC`) contem falhas mesmo quando um bug de memoria ocorre.
