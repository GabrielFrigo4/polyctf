---
name: audit-to-ctf
description: Use when transforming a real project (personal or team) into an honest declarative PolyCTF challenge or track, without hacks or artificial downgrades.
---

# Audit-to-CTF (Auditoria Honesta para PolyCTF)

## Princípios Invioláveis

1. **Zero gambiarra e zero downgrade artificial:** Nunca rebaixe a versão do SO, kernel, banco ou biblioteca só para "fazer um exploit funcionar". Reproduza fielmente o SO, runtime, permissões e mitigações reais do projeto alvo.
2. **Honestidade radical:** Se o projeto resistiu a uma auditoria séria sem vetor realista explorável na configuração real, declare claramente que **o sistema resistiu** e reporte apenas oportunidades de hardening defensivo, sem inventar SUID falso, SSH sem senha ou backdoor.
3. **Pacote 100% declarativo:** Entregue o resultado em pasta aberta dentro de `tracks/<id>/` (zero `.zip` no Git) contendo `track.toml`, `intro.md`, `dossier.md`, `almanac.md`, `writeup.md`, `app/` (montado apenas dentro da VM/container) e `verify.py`.

## Fluxo de Execução

1. **Mapear o projeto alvo:** Identifique SO real (`target.os`), runtime (`vm`, `container`, `jail`, `zone`), modelo de hospedagem (`hosting`), estilo de construção (`craft`) e ciclo de vida (`lifecycle`).
2. **Auditoria de superfície real:** Busque vetores reais (controle de acesso/RLS, IDOR, SSRF, desserialização, misconfig de proxy/container, falhas de lógica, exposição de segredos ou permissões reais de serviço).
3. **Escolha do nível de assistência:** Pergunte ou aplique o nível desejado: `sandbox`, `tutorial` (com passo a passo guiado no `intro.md`), `easy`, `medium` ou `hard`.
4. **Geração e verificação:** Monte o pacote declarativo com `[infra]` preenchido, flag dinâmica via `POLYCTF_FLAG_DIR` e execute `verify.py` ponta a ponta antes de entregar.
