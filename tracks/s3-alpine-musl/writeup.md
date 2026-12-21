# Writeup — s3-alpine-musl (Minimalist Edge)

- **Nivel 1:** Scripts OpenRC enxutos devem definir `command_user` nao privilegiado e proteger `pidfile` e arquivos de configuracao em `/etc/conf.d/`.
- **Nivel 2:** `su-exec` realiza queda de privilegio direta sem persistencia de shell privilegiado; scripts `ash` devem seguir POSIX estrito.
- **Nivel 3:** `musl` utiliza `mallocng`, que separa metadados de alocacao e impoe checagens estritas contra corrupcao silenciosa de heap.
