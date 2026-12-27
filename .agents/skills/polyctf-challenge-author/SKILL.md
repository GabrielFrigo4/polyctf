---
name: polyctf-challenge-author
description: Use when creating a complete drop-in PolyCTF challenge challenge (~20 min) combining usability, didactics, gamification, dossier, almanac, and automated verification.
---

# PolyCTF Desafio Challenge Orchestrator

Orquestra a criação completa de um desafio autocontido em `tracks/challenge-<slug>/` pronto para descoberta automática.

## Fluxo de Entrega

1. **Manifesto (`track.toml`)**: definir `mode = "challenge"`, `section = "containers"`, `[flags] prefix` diegético e `[[levels]]` completo.
2. **Alvo Executável**: serviço ou binário real, leve e autocontido usando versões atuais.
3. **Dossiê (`dossier.md` + `leaks/`)**: narrativa envolvente, pistas OSINT e trechos/esquemas vazados fiéis ao alvo.
4. **Almanaque (`almanac.md` ou `almanac/*.md`)**: cobertura integral das técnicas exigidas, sempre com exemplos genéricos sem spoilers.
5. **Verificador (`verify.py`)**: prova automatizada de solubilidade rodando fim a fim e retornando `0`.
6. **Validação**: executar `python3 -m polyctf verify challenge-<slug>`, `unittest`, `.scripts/audit/all.py` e `make ci`.
