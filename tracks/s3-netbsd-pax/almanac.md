# Almanaque: NetBSD PaX, Veriexec e NPF

- **PaX**: consulte `sysctl security.pax` e `paxctl -v <binario>`; `MPROTECT` impede transições W->X em memória.
- **Veriexec**: `veriexecctl query <caminho>` verifica assinatura criptográfica contra `/etc/signatures`.
- **NPF**: valide regras com `npfctl validate` antes de recarregar em produção.
