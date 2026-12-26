# Dossiê: Operação ElfAudit

## Contexto

O pipeline de publicação de um daemon C só deve aprovar binários que cumpram todas as mitigações de memória e restrição de syscalls simultaneamente.

## Superfície de Auditoria

- Endpoint: `POST /api/audit` (porta `8098`)
- Artefato vazado: `leaks/elf_baseline.json`

## Checklist Defensivo

1. Exija `pie: true`, `nx: true`, `canary: true` e `relro: "full"`.
2. Exija sandbox de syscalls ativo (`seccomp`, `capsicum` ou `pledge`).
3. Submeta o perfil validado para obter o recibo final.
