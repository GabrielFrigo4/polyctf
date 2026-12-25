# Almanaque: OpenBSD chroot, pledge(2) e unveil(2)

- **`httpd(8)`**: executa por padrão em `chroot /var/www` sem privilégios de root.
- **`pledge(2)` / `unveil(2)`**: declare apenas as promessas mínimas (ex.: `stdio rpath`) e trave a visão do filesystem com `unveil(NULL, NULL)`.
- **`doas(1)` e `pf(4)`**: mantenha `/etc/doas.conf` com permissão `0600` e comece `/etc/pf.conf` com `block all`.
