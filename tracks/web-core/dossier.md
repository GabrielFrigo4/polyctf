# Dossiê: Glass Console (S1 Web Core)

Operação de auditoria em portal web multi-SO (Debian, Rocky, Alpine, FreeBSD, Devuan, OmniOS) expondo quatro camadas progressivas de controle de acesso: confiança em cabeçalhos de cliente, IDOR em consulta de registros, exposição de rota administrativa e verificação de baseline endurecido.

## Objetivo

Auditar cada rota de nível (`L1` a `L4`) e recuperar as quatro flags dinâmicas `POLYCTF{...}` armazenadas em `POLYCTF_FLAG_DIR`.
