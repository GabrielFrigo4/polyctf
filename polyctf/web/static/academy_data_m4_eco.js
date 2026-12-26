(() => {
	"use strict";

	const { node } = window.PolyAcademyData;

	function col(x, id, title, sub, text, rows) {
		const ys = [16, 72, 128, 184, 240, 296];
		const out = [node(id, [x, ys[0], 136, 44], title, sub, text, "hd")];
		rows.forEach((r, i) =>
			out.push(node(`${id}-${i + 1}`, [x, ys[i + 1], 136, 44], r[0], r[1], r[2])),
		);
		return out;
	}

	const ecoNodes = [
		...col(
			115,
			"win",
			"Windows",
			"NT + Win32",
			"Ordem canônica #1. Núcleo NT com subsistema Win32.",
			[
				["ntoskrnl + DLLs", "ucrtbase -> ntdll", "Cadeia de 3 DLLs até o kernel NT."],
				[
					"PowerShell / CMD",
					"Win32 / MSYS2",
					"Userland Windows nativo + ferramentas POSIX opcionais.",
				],
				["SCM", "services.msc", "Gerenciador central de serviços do Windows."],
				[
					"QEMU + WHPX",
					"AppContainer",
					"Virtualização nativa e WHPX no Windows Home/Pro.",
				],
				["winget / scoop", "Pacotes", "Gerenciadores modernos de pacotes no Windows."],
			],
		),
		...col(
			261,
			"lin",
			"Linux",
			"Kernel + Distro",
			"Ordem canônica #2. Kernel único com userland modular por distribuição.",
			[
				[
					"glibc ou musl",
					"ptmalloc2/mallocng",
					"ABI de syscalls estável; musl é enxuta (Alpine).",
				],
				["GNU / BusyBox", "coreutils", "Ferramentas variam conforme a distribuição."],
				["systemd/OpenRC", "init à escolha", "Serviços por units ou scripts leves."],
				["namespaces", "LXC / Incus", "Contêineres compartilham o kernel do host."],
				[
					"apt / dnf / apk",
					"Por distro",
					"Cada família mantém seu próprio gerenciador.",
				],
			],
		),
		...col(
			407,
			"fbsd",
			"FreeBSD",
			"Base integrada",
			"Ordem canônica #3. Kernel e userland versionados juntos.",
			[
				[
					"Kernel + libc",
					"Mesma árvore",
					"Atualizados em sincronia na base do sistema.",
				],
				["Base BSD", "sh, pkg, doas", "Ferramentas da base separadas de /usr/local."],
				["rc.d", "service", "Scripts declarativos simples e previsíveis."],
				[
					"Jails + Capsicum",
					"Isolamento nativo",
					"[[Jail]] e modo de capacidades no kernel.",
				],
				["pkg / Ports", "/usr/local", "Pacotes binários e compilação via Ports."],
			],
		),
		...col(
			553,
			"obsd",
			"OpenBSD",
			"Minimalista",
			"Ordem canônica #4. Foco extremo em auditoria e segurança padrão.",
			[
				["Kernel + libc", "pinsyscalls", "Valida até a origem da chamada de sistema."],
				["Base enxuta", "ksh, doas", "Privilégios mínimos e sem serviços supérfluos."],
				["rc.d / rcctl", "Serviços", "Controle unificado e limpo de daemons."],
				[
					"pledge + unveil",
					"Sandbox nativo",
					"Restringe syscalls e caminhos visíveis por processo.",
				],
				["pkg_add", "/usr/local", "Pacotes assinados e binários enxutos."],
			],
		),
		...col(
			699,
			"nbsd",
			"NetBSD",
			"Portável",
			"Ordem canônica #5. Portabilidade ampla e proteções PaX.",
			[
				["Kernel + libc", "PaX integrado", "Base integrada com foco em código limpo."],
				["Base NetBSD", "sh, ksh", "Ambiente consistente em dezenas de arquiteturas."],
				["rc.d", "rcorder", "Ordem explícita de boot por dependências."],
				["PaX + chroot", "MPROTECT/ASLR", "Mitigações de memória nativas e Veriexec."],
				["pkgsrc", "/usr/pkg", "Árvore multi-SO concentrada em /usr/pkg."],
			],
		),
		...col(
			845,
			"ill",
			"illumos",
			"SVR4 / Solaris",
			"Ordem canônica #6. Herdeiro open-source do Solaris (OmniOS, SmartOS).",
			[
				[
					"libc.so.1",
					"Única ABI oficial",
					"Syscalls diretas sem libc não são garantidas.",
				],
				[
					"Userland SVR4",
					"/usr/bin + /opt",
					"Ferramentas tradicionais Solaris + GNU opcionais.",
				],
				["SMF (svcadm)", "FMRI", "Serviços com árvore de dependências e autoreparo."],
				[
					"Zones + RBAC",
					"privileges(7)",
					"[[Zones]] isolam sistemas completos no kernel.",
				],
				["pkg / pkgsrc", "/opt/ooce", "Pacotes IPS no OmniOS ou pkgsrc no SmartOS."],
			],
		),
	];

	window.PolyAcademyM4 = { col, ecoNodes };
})();
