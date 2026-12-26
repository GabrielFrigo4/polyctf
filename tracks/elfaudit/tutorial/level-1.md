# Walkthrough — ElfAudit Nivel 1

```mermaid
flowchart LR
    A[Binario ELF] --> B[PIE + NX + Canary]
    B --> C[Full RELRO + Seccomp]
    C --> D[Release Gate OK]
```

Combine sempre `-fPIE -pie`, `-fstack-protector-strong`, `-Wl,-z,relro,-z,now`, NX e restricao de syscalls.
