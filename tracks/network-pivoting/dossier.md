# Dossiê: Crossbridge (Network Pivoting)

Topologia isolada `AttackBox -> Pivot -> Target` sobre loopback. Audite a segmentação interna, ordem de avaliação de regras de firewall, acesso controlado via túnel de pivot e postura Zero-Trust (`default-deny` + `PermitOpen`).

## Objetivo

Validar cada camada de segmentação (`L1`–`L4`) e coletar as quatro flags `POLYCTF{...}`.
