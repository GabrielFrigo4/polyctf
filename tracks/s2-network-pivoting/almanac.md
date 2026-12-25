# Almanaque: Firewalls e Pivoteamento

- **Ordem de regras**: `pf` usa last-match (exceto com `quick`), `nftables`/`ipfilter`/`npf` avaliam na ordem declarada.
- **Restrição de SSH**: combine `AllowTcpForwarding local` com `PermitOpen 127.0.0.1:<porta>` no `sshd_config` do host pivot.
- **Default-deny**: bloqueie todo tráfego de saída e encaminhamento não explicitamente autorizado.
