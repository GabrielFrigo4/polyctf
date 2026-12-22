---
name: polyctf-usability
description: Use when building, verifying, or debugging PolyCTF runtime provisioning, host support tiers, container-first AttackBox plans, or automated solvability checks.
---

# PolyCTF Usability & Solvability

Garante execução out of the box, zero fricção de permissão e solubilidade comprovada na versão mais recente do alvo.

## Checklist Obrigatório

1. Reaproveitar a engine de ciclo de vida de `Shell` e `Setup` sem duplicar scripts de hypervisor.
2. Manter política de suporte clara:
    - **Classe 1**: FreeBSD, Linux, Windows (testados em hardware físico).
    - **Classe 2**: OpenBSD, NetBSD, illumos, macOS (mantidos em paralelo, sem rótulo `experimental`).
3. Priorizar a trilha de **containers** (`debian` no Linux, `devuan` no FreeBSD) antes de VMs pesadas.
4. Garantir que todo desafio tenha `verify.py` (ou `solve.sh`) executável via `python3 -m polyctf verify <id>` retornando `0`.
5. Em alvos endurecidos (como OpenBSD), projetar falhas reais compatíveis com as mitigações atuais (`W^X`, `ASLR`, `RETGUARD`, `pinsyscalls`).
