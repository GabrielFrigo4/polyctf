# Almanaque: Alpine Linux, OpenRC e musl

- **OpenRC**: defina `command_user="usuario:grupo"` e `supervisor=supervise-daemon` nos scripts em `/etc/init.d/`.
- **Privilégio mínimo**: use `su-exec` em entrypoints minimalistas para evitar processos PID 1 extras.
- **musl `mallocng`**: mantém metadados fora de banda (out-of-band) com guard pages, mitigando corrupções clássicas de chunk inline.
