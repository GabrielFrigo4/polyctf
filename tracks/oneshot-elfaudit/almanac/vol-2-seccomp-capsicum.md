# Volume 2: Filtros de Syscalls (seccomp, Capsicum e pledge)

Mesmo que uma falha de memória aconteça, restringir as [[Syscall]] permitidas limita drasticamente o dano:

- **Linux:** `seccomp-bpf` filtra números e argumentos de syscalls.
- **FreeBSD:** `Capsicum` (`cap_enter(2)`) coloca o processo em modo de capacidades sobre descritores já abertos.
- **OpenBSD:** `pledge(2)` declara promessas de alto nível e `unveil(2)` restringe caminhos visíveis.
