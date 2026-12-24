# TODO: PolyCTF

## Fase 1 — Núcleo e Web UI (`v0.1.0`) — Concluído

- Orquestrador Python stdlib (`polyctf/core/`) e CLI (`doctor`, `track`, `up`, `down`, `reset`, `submit`, `web`).
- Servidor Web local restrito a `127.0.0.1` com CSP estrita e proteção CSRF.
- Flags dinâmicas HMAC-SHA256 com verificação em tempo constante.

## Fase 2 — Multi-SO, Containers e AttackBox (`v0.2.0`) — Concluído

- Catálogo dos 7 SOs alvo, AttackBox isolada e comparador de mitigações.
- Perfis de containers para Linux (`incus`), FreeBSD (`jail`) e illumos (`zone`).
- Matriz de 15 trilhas declarativas e suíte de testes antifrágeis.

## Fase 3 — Blueprint v2: Pilares, Modos e Agentes (`v0.3.0`) — Concluído

- Política formal Classe 1 (FreeBSD, Linux, Windows) e Classe 2 (OpenBSD, NetBSD, illumos, macOS).
- Dois modos de jogo (`track` e `oneshot`), Dossiê (`dossier.md` + `leaks/`) e Almanaque Técnico (multi-volume).
- Verificador automatizado de solubilidade (`polyctf verify <id>`) e AttackBox container-first (Debian/Devuan).
- Skills de autoria em `.agents/skills/` e desafio autocontido `oneshot-ledgermind`.

## Próximos Passos

- Integração do operador de HQ local com Gemma 4 descrita em [EVOLUTION.md](EVOLUTION.md).
- Expansão de desafios `oneshot` e validação E2E em containers nos hosts Classe 1.
