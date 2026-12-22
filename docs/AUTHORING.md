# Contrato Declarativo de Autoria

Qualquer pasta dentro de `tracks/<id>/` que siga este contrato é descoberta automaticamente pelo PolyCTF na primeira execução.

## Estrutura Recomendada

```text
tracks/<id>/
  track.toml
  README.md
  dossier.md
  leaks/
  almanac.md
  verify.py
  writeup.md
```

Para desafios com múltiplas rotas, substitua `almanac.md` por volumes em `almanac/vol-1-*.md`, `almanac/vol-2-*.md`.

## Campos Principais do `track.toml`

- `[track]`: `id`, `codename`, `summary`, `version`, `mode` (`"track"` ou `"oneshot"`), `section` (`"containers"`, `"vms"`, `"specialized"`, `"binexp"`), `runtime`, `host_os`, `supported_oses`, `unlock_writeup_on_solve`.
- `[flags]`: `dynamic_dir`, `env_override`, `prefix` (prefixo diegético opcional, default `"POLYCTF"`).
- `[[levels]]`: `number`, `title`, `category`, `port`, `points`, `flag_file`, `briefing`, `hints`, `learning_goal`, `atomic_skills`.

## Regras de Qualidade

1. **Versões atuais**: use sempre a versão mais recente do SO e das bibliotecas alvo.
2. **Solubilidade comprovada**: inclua `verify.py` (ou `solve.sh`) executável via `python3 -m polyctf verify <id>` retornando código `0` em caso de sucesso.
3. **Almanaque sem spoilers**: documente 100% das ferramentas e classes de falha exigidas usando sempre exemplos genéricos.
4. **Flags diegéticas**: prefira respostas e prefixos coerentes com a história do desafio em vez de `flag.txt` genérico.
