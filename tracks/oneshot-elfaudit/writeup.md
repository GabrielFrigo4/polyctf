# Writeup: ElfAudit

A aprovação do release-gate exige a conjunção de todas as mitigações ELF (`pie`, `nx`, `canary`, `relro: "full"`) somadas a um filtro ativo de chamadas de sistema (`seccomp`, `capsicum` ou `pledge`), liberando o recibo `ELFAUD{pie_nx_canary_seccomp_verified}`.
