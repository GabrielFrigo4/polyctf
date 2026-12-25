# Dossiê: OmniOS Zones, SMF & RBAC (S3 Hardening)

Auditoria em illumos/OmniOS cobrindo proteção de propriedades SMF (`read_authorization` e `method_context`), RBAC granular (`pfexec`, `exec_attr`, `prof_attr`) e isolamento de Native Zones (`limitpriv` e `lofs` read-only).

## Objetivo

Validar as políticas SMF, RBAC e Zone (`L1`–`L3`) para liberar as flags `POLYCTF{...}`.
