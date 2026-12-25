# Almanaque: OmniOS Zones, SMF e RBAC

- **SMF**: inspecione serviços com `svcs -xv` e propriedades com `svcprop`; proteja segredos com `read_authorization`.
- **RBAC**: substitua `uid=0` amplo por privilégios mínimos em `exec_attr` e inspecione processos com `ppriv`.
- **Zones**: restrinja privilégios da zona via `zonecfg` (`set limitpriv=...`) e monte diretórios compartilhados `lofs` em modo `ro`.
