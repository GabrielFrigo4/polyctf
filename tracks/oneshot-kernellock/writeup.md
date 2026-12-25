# Resolução: KernelLock: Mitigações e ABI Binária

## Causa raiz

Correlacionar proteções de compilação (PIE, RELRO completo, NX/W^X) com sandboxing do sistema operacional (seccomp, Capsicum, pledge).

## Remediação

Aplique validação estrita no servidor e princípio do menor privilégio.
