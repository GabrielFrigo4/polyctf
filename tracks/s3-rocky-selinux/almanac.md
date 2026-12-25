# Almanaque: SELinux, firewalld e Podman Rootless

- **SELinux**: verifique com `getenforce`, inspecione rótulos com `ls -Z` e audite negações com `ausearch -m avc -ts recent`.
- **firewalld**: evite zona `trusted` em interfaces expostas; prefira regras granulares com `firewall-cmd --list-all`.
- **Podman Rootless**: use `subuid`/`subgid` e volumes com `:Z,ro` para manter confinamento SELinux.
