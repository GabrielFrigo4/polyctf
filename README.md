# PolyCTF

Plataforma local, offline e multi-SO para prática de cibersegurança ofensiva e defensiva, guiada por três pilares: **Usabilidade**, **Didática Autocontida** e **Gamificação**.

## Política de Suporte de Hosts (Classe 1 vs Classe 2)

| Classe       | Hosts                           | Compromisso                                                                              |
| :----------- | :------------------------------ | :--------------------------------------------------------------------------------------- |
| **Classe 1** | FreeBSD, Linux, Windows         | Hardware físico disponível. Testados ponta a ponta e suportados out of the box.          |
| **Classe 2** | OpenBSD, NetBSD, illumos, macOS | Mantidos e atualizados em paralelo à Classe 1, sem hardware bare-metal para teste local. |

## Dois Modos de Jogo

- **Trilhas Principais (`track`)**: progressão linear e interconectada (`1.1` invasão inicial, `1.2` pós-exploração, `1.3` binary exploitation) com foco didático nas fases intermediárias e imersão total no desafio final.
- **Desafios Autocontidos (`oneshot`)**: missões rápidas (~20 min) com história fechada, flags diegéticas e suporte a criação sob demanda via contrato declarativo.

## Artefatos In-Universe por Desafio

- **Dossiê de Pré-Invasão (`dossier.md` + `leaks/`)**: inteligência de recon e arquivos vazados para análise local antes de atacar o alvo.
- **Almanaque Técnico (`almanac.md` ou `almanac/*.md`)**: manual de referência com cobertura integral das ferramentas e técnicas exigidas, sempre com exemplos genéricos sem spoilers literais.
- **Verificador Automatizado (`verify.py` / `solve.sh`)**: prova executável de solubilidade contra a versão mais recente do alvo (`polyctf verify <id>`).

## Execução Container-First e AttackBox

Por padrão, o PolyCTF prioriza a trilha de **containers** para evitar alocação antecipada de RAM em hipervisores:

- **Linux**: AttackBox **Debian** (Incus).
- **FreeBSD**: AttackBox **Devuan** (Jail/Linuxulator).
- **Windows**: execução nativa como host reutilizando a camada de virtualização de `Shell`/`Setup`.

## Quickstart

```sh
python3 -m polyctf doctor
python3 -m polyctf track list --mode track
python3 -m polyctf track list --mode oneshot
python3 -m polyctf verify oneshot-ledgermind
python3 -m polyctf web --port 8787
```

## Web UI Multi-Tela, Academia "Sun Tzu" e Operador HQ

A Web UI (`polyctf web`) navega por hash router: `#menu`, `#select/campaign`, `#select/oneshot`, `#lobby/<trilha>`, `#op/<trilha>/<so>/<nivel>`, `#academy`, `#prologue`, `#almanac` e `#options`. Dicas só aparecem sob demanda na tela de operação. A Academia traz 5 diagramas SVG interativos e a Jornada 0 (terminal simulado) antecede o oneshot `oneshot-ledgermind`.

O **Operador HQ** é 100% opcional: com Ollama em loopback, `POLYCTF_HQ_URL` (padrão `http://127.0.0.1:11434`) e `POLYCTF_HQ_MODEL` (padrão `gemma4:e4b`), `GET /api/hq/status` e `POST /api/hq/ask` respondem usando apenas sumário, briefing, dossiê e almanaque, com flags sempre redigidas. Offline, a UI exibe "HQ Offline (opcional)" sem afetar o jogo.

`POST /api/tracks/<id>/verify` na Web UI só executa trilhas embutidas; a CLI (`polyctf verify`) permanece livre.

## Documentação

- [Contrato de Autoria (`docs/AUTHORING.md`)](docs/AUTHORING.md)
- [Plano de Evolução (`EVOLUTION.md`)](EVOLUTION.md)
- [Governança (`AGENTS.md`)](AGENTS.md)
- [Roadmap (`TODO.md`)](TODO.md)
