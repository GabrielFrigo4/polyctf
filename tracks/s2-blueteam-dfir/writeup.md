# Writeup — s2-blueteam-dfir (Silent Trace)

- **Nivel 1:** Mesmo evento de autenticacao gera formatos distintos (`journald` estruturado vs `syslog` textual vs `/var/adm/messages`).
- **Nivel 2:** Persistencia sempre deixa trilha nos diretorios de inicializacao nativos (`systemd`, `OpenRC`, `rc.d`, `SMF`).
- **Nivel 3:** Cruzar logs de firewall (`pflog`, `nftables`, `npf`, `ipmon`) com a timeline do host confirma o alcance do incidente.
- **Nivel 4:** Padronizar timestamps em UTC e encaminhar logs para coletor externo reduz risco de adulteracao local.
