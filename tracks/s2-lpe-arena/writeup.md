# Writeup — s2-lpe-arena (Inside Wire)

- **Nivel 1:** Politicas de delegacao sem restricao de argumentos ou limpeza de ambiente criam caminhos indiretos para usuarios de servico.
- **Nivel 2:** Scripts executados por agendadores em diretorios gravaveis por grupos amplos violam a fronteira de confianca.
- **Nivel 3:** Capabilities e privilegios granulares reduzem risco em comparacao ao SUID tradicional, mas exigem revisao de escopo.
- **Nivel 4:** Combinar `PATH` absoluto, `env_reset`, `nosuid`/`noexec` e usuarios `nologin` encerra a maioria das falhas classicas de LPE.
