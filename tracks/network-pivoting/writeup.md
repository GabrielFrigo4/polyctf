# Writeup — s2-network-pivoting (Crossbridge)

- **Nivel 1:** O mapeamento de rotas e interfaces do Pivot revela o segmento interno inacessivel diretamente da AttackBox.
- **Nivel 2:** Diferencas de semantica (`first-match` vs `last-match`/`quick`) geram regras inesperadas quando auditadas sem cuidado.
- **Nivel 3:** Encaminhamento autorizado atravessa o Pivot para o Alvo interno; em producao, isso deve ser limitado por `PermitOpen` e ACLs de rede.
- **Nivel 4:** Default-deny na camada de roteamento e restricao explicita no `sshd_config` eliminam pivoteamento lateral amplo.
