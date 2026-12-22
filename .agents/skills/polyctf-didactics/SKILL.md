---
name: polyctf-didactics
description: Use when authoring PolyCTF curricula, pre-engagement dossiers, leaked recon artifacts, or non-spoiler technical almanac volumes.
---

# PolyCTF Didactics, Dossier & Almanac

Mantém o aprendizado autocontido para que o jogador resolva o desafio sem depender de fontes externas.

## Artefatos In-Universe

1. **Dossiê de Pré-Invasão (`dossier.md` + `leaks/`)**:
    - Reúne recon, contexto social, pistas de serviço e arquivos vazados consistentes com o alvo real.
    - Todo artefato em `leaks/` deve ser seguro, legível e livre de segredos reais do host.
2. **Almanaque Técnico (`almanac.md` ou `almanac/*.md`)**:
    - Cobre 100% das ferramentas, comandos e classes de falha exigidas no caminho canônico.
    - Usa exclusivamente exemplos genéricos (outros nomes de tabela, arquivo, rota ou offset) sem spoilers literais.
    - Para desafios com múltiplas rotas, divide o conteúdo em volumes (`vol-1-*.md`, `vol-2-*.md`).
3. Links externos (RFCs, Wikipédia, man pages) entram apenas como aprofundamento opcional.
