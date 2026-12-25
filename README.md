# PolyCTF

Plataforma local e declarativa de treinamento ofensivo e defensivo multi-sistema, projetada para executar trilhas progressivas e desafios isolados em máquinas virtuais, containers, jails e zones.

## Arquitetura e Catálogo

- **Pacotes 100% declarativos:** Trilhas e desafios vivem como pastas abertas em `tracks/<id>/` (com `track.toml`, `intro.md`, `dossier.md`, `almanac.md`, `writeup.md`, `leaks/` e `app/`) e podem ser compartilhados ou importados via `.polyctf.zip` / `.tar.*` sem execução de código no host.
- **Taxonomia ortogonal `[infra]`:** Cada operação descreve de forma independente onde roda (`vps`, `cloud`, `paas`, `shared`, `homelab`), como foi construída (`ai-vibe`, `ai-assisted`, `handcrafted-dev`, `artisan-sec`, `enterprise-sec`), seu ciclo de vida opcional (`pet`, `cattle`, `drifted`) e sua dificuldade (`sandbox`, `tutorial`, `easy`, `medium`, `hard`).
- **Catálogo de sistemas por papel:**
    - **Global (Ataque e Alvo):** Windows Server 2025, Ubuntu 26.04 LTS, Debian 13, Devuan 6 (essencial para Linuxulator e LX-Zones sem systemd), Alpine Linux, Rocky Linux 10, FreeBSD, OpenBSD, NetBSD e illumos (OmniOS).
    - **Exclusivo AttackBox:** Kali Linux headless.
    - **Exclusivo Alvo (Cloud Moderna):** Amazon Linux 2023, Oracle Linux, Azure Linux 4.0, Flatcar Container Linux e Talos Linux, além de suporte a `[target.custom_image]` e pinagem de imagem/kernel para CVEs históricos.
- **Runtimes suportados:** `any`, `vm` (QEMU com KVM/WHPX/HVF/NVMM, bhyve, vmm; sem fallback silencioso para TCG), `container`, `incus`, `lxc`, `podman`, `docker`, `jail`, `jail-linux`, `zone` e `zone-lx`.

## Uso Rápido

```sh
make play    # Inicia a interface web local em http://127.0.0.1:8765
make test    # Executa toda a suíte de testes unitários e de segurança
```

## Referências e Inspiração

Construído com foco em rigor de sistemas operacionais, segurança prática e didática inspirada em criadores técnicos como **Low Level** (anteriormente _Low Level Learning_).
