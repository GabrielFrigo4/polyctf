# Writeup — s3-omnios-zones (Sunlit Zones)

- **Nivel 1:** Propriedades de servico SMF ficam legiveis dependendo das autorizacoes `read_authorization`; segredos nao devem residir em claro no XML.
- **Nivel 2:** RBAC substitui sudo generico por perfis (`prof_attr`, `exec_attr`), mas entradas amplas de `uid=0` ou `euid` continuam sendo risco.
- **Nivel 3:** Zones limitadas por `limitpriv` e montagens `lofs` somente leitura combinadas com observabilidade via DTrace oferecem isolamento auditavel.
