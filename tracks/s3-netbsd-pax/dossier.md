# Dossiê: NetBSD PaX & Veriexec (S3 Hardening)

Auditoria das defesas nativas do NetBSD: `PaX` (`MPROTECT`, `ASLR`, `Segvguard`), integridade de binários via `Veriexec` e filtragem `npf` com isolamento de componentes em Rump kernels.

## Objetivo

Validar as três camadas de defesa do NetBSD (`L1`–`L3`) e obter as flags `POLYCTF{...}`.
