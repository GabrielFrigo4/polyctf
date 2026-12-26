# Writeup — s3-rocky-selinux (Labelled Cage)

- **Nivel 1:** Manter `SELinux` em modo Enforcing e corrigir contextos/booleans especificos via `semanage` e `restorecon` evita desativar o MAC.
- **Nivel 2:** Zonas mal atribuídas ou `rich rules` amplas no `firewalld` expoem portas que deveriam ficar restritas ao segmento interno.
- **Nivel 3:** Em Podman rootless, volumes com rotulo privado (`:Z`), somente leitura (`:ro`) e `subuid`/`subgid` isolam o processo do host.
