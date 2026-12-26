# PolyCTF — FUTURE (Parking Lot)

Este documento reúne propostas **explicitamente separadas do backlog imediato**. Nenhum item abaixo é requisito para a operação atual do PolyCTF, e todos devem preservar o princípio de execução local-first, offline por padrão e CSP estrita.

## 1. Assistente In-Game Configurável (Opcional)

Permitir que o jogador habilite, de forma explícita e opt-in nas opções da interface web, um copiloto contextual para:

- Dicas graduais e socráticas durante a investigação (sem entregar a flag ou o exploit literal).
- Debriefing pós-solução explicando o porquê da vulnerabilidade, mitigações equivalentes entre SOs e próximos passos de endurecimento.

### Backends previstos

- **Ollama + Gemma local:** comunicação restrita a `http://127.0.0.1:11434` (modelo local selecionado pelo usuário), garantindo operação 100% offline e zero envio de dados para terceiros.
- **Antigravity CLI (`agy`):** integração opcional via subprocesso local disparado pelo backend do PolyCTF apenas quando configurado pelo usuário e autenticado na máquina.

### Garantias obrigatórias

- **Desabilitado por padrão:** sem modelo configurado, o jogo permanece 100% offline e funcional apenas com Dossiê, Almanaque e terminal manual.
- **CSP estrita preservada:** o navegador conversa exclusivamente com a API local do PolyCTF (`connect-src 'self'`), nunca diretamente com provedores externos.
- **Isolamento de contexto:** o prompt enviado ao assistente recebe apenas metadados públicos da trilha e o estado da etapa atual (nunca `secret.key` ou flags reais).

## 2. Internacionalização (i18n)

Preparar o suporte futuro a múltiplos idiomas (a partir de PT-BR → EN) sem comprometer a simplicidade da arquitetura sem bundler:

- Extrair strings estáticas da interface web (`polyctf/web/static/*.js`) para catálogos JSON locais por locale (`polyctf/web/static/i18n/<locale>.json`).
- Permitir metadados e walkthroughs localizados por trilha (ex.: `tutorial/level-<n>.en.md`, `dossier.en.md`, `almanac.en.md`) com fallback determinístico para o idioma padrão (`pt-BR`).
- Adicionar seletor de idioma persistido apenas localmente (`localStorage` ou `state.db`), mantendo zero requisições externas.
