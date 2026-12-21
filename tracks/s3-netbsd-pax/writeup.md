# Writeup — s3-netbsd-pax (Portable Shield)

- **Nivel 1:** `PaX MPROTECT` impede transicoes W->X; `Segvguard` limita tentativas repetidas de crash no mesmo binario.
- **Nivel 2:** `Veriexec` valida hashes criptograficos no `execve`, bloqueando execucao de binarios ou scripts nao autorizados.
- **Nivel 3:** `npf` com grupos explicitos e `rump` separam politica de rede e drivers do kernel principal.
