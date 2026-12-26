# Almanaque: Mitigações Binárias Cross-OS

- **Stack**: `-fstack-protector-strong` (GCC/Clang) e `RETGUARD` (OpenBSD).
- **Heap**: `ptmalloc2` (glibc), `mallocng` (musl), `jemalloc` (FreeBSD/NetBSD) e `otto malloc` (OpenBSD).
- **Format Strings**: sempre use `printf("%s", buf)`, `-Wformat=2 -Werror=format-security` e `_FORTIFY_SOURCE=2`.
- **Sandboxing**: `seccomp-bpf` (Linux), Capsicum (FreeBSD), `pledge`/`unveil` (OpenBSD), PaX/Veriexec (NetBSD), RBAC/Zones (illumos).
