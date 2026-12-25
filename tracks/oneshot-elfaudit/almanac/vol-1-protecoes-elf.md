# Volume 1: Proteções de Binários ELF

Binários modernos em Linux e BSD combinam quatro pilares de compilação e ligação:

- **PIE (`-fPIE -pie`):** permite que o executável aproveite [[ASLR]].
- **NX:** marca pilha e heap como não-executáveis.
- **Stack Canary (`-fstack-protector-strong`):** detecta corrupção do quadro de pilha.
- **Full RELRO (`-Wl,-z,relro,-z,now`):** protege a tabela GOT contra sobrescrita em tempo de execução.
