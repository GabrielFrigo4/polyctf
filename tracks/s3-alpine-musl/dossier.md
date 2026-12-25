# Dossiê: Alpine Musl (S3 Hardening)

Trilha dedicada a Alpine Linux: serviços minimalistas OpenRC (`command_user`, `pidfile`), queda de privilégios com `su-exec` em vez de wrappers pesados e características de segurança do alocador `mallocng` da `musl`.

## Objetivo

Auditar as configurações OpenRC e `musl` (`L1`–`L3`) para liberar as flags `POLYCTF{...}`.
