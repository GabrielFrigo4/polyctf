# PolyCTF: Plano de Evolução

Este documento registra a evolução futura da plataforma local sem interferir na operação clássica (almanaque técnico + terminal manual).

## Operador de HQ Local com Gemma 4

- Integrar um modelo **Gemma 4** local na interface web do PolyCTF atuando como um operador no fone do jogador ("o cara no ponto").
- Responder dúvidas contextuais de forma diegética e socrática quando o jogador trava, sem entregar spoilers literais nem substituir a leitura do almanaque.
- Funcionar 100% offline sobre a API local em loopback (`127.0.0.1`), preservando privacidade e zero telemetria.

## Inteligência e Desbloqueio Progressivo

- Desbloquear novos trechos do **Dossiê de Pré-Invasão**, novos `leaks/` ou volumes adicionais do **Almanaque Técnico** conforme o jogador resolve cada etapa de uma trilha.
- Manter flags diegéticas e verificadores automatizados (`verify.py`) obrigatórios para cada nova fase ou desafio autocontido.

## Paridade de UX sem Fricção no Windows

- Aproveitar `Hyper-V Administrators` para operações rotineiras sem exigir terminal aberto manualmente como Administrador.
- Disparar elevação nativa pontual (UAC) apenas quando uma operação específica exigir privilégio elevado.
