---
name: polyctf-gamification
description: Use when crafting PolyCTF narratives, diegetic flags, challenge pacing, or local web UI polish for tracks and challenge challenges.
---

# PolyCTF Gamification & Diegetic Design

Transforma exercícios técnicos em operações coerentes, envolventes e visualmente claras.

## Regras de Design

1. **Flags Diegéticas**: use prefixo e narrativa coerentes com a história (`[flags] prefix = "..."`), evitando `flag.txt` genérico.
2. **Equilíbrio por Modo**:
    - `track`: fases intermediárias favorecem Didática; encerramento de nível entrega imersão completa.
    - `challenge`: sessões rápidas (~20 min) com narrativa fechada e foco forte em Gameplay.
3. **Interface Web Local**:
    - Manter bind estrito em `127.0.0.1`, CSP restrita e proteção CSRF em mutações.
    - Expor acesso claro a Dossiê, `leaks/`, Almanaque Técnico (com seletor de volumes) e verificação de solubilidade.
