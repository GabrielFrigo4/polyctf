(() => {
	"use strict";

	const { node, edge, register } = window.PolyAcademyData;

	function unixStack(libName, libSub, libDesc, kernName, kernSub, kernDesc) {
		return {
			nodes: [
				node(
					"app",
					[260, 18, 340, 56],
					"Programa C / Binário ELF",
					"Userland (Ring 3) · PIE · Canary · NX",
					"Código compilado chama funções padrão sem falar diretamente com o hardware.",
					"hd",
				),
				node("lib", [260, 110, 340, 58], libName, libSub, libDesc),
				node("kern", [260, 204, 340, 58], kernName, kernSub, kernDesc, "accent"),
				node(
					"mit",
					[630, 110, 200, 152],
					"Mitigações",
					"NX · ASLR · PIE · Full RELRO",
					"Impedem execução na pilha, randomizam endereços e travam a tabela GOT após a carga.",
				),
			],
			edges: [edge("app", "lib"), edge("lib", "kern")],
		};
	}

	register({
		id: "m5",
		svgId: "svg-m5-binary",
		title: "5. Binário",
		summary:
			"De C e libc até o kernel: syscalls, pilha/heap e mitigações na ordem canônica dos sistemas.",
		viewBox: "0 0 860 290",
		variants: [
			{
				id: "windows",
				label: "Windows",
				nodes: [
					node(
						"app",
						[250, 14, 360, 44],
						"Executável PE (C/C++)",
						"Ring 3 · CFG · DEP · ASLR",
						"Aplicações Windows raramente disparam syscalls diretas: passam por 3 DLLs ordenadas.",
						"hd",
					),
					node(
						"ucrt",
						[250, 74, 360, 44],
						"1. ucrtbase.dll",
						"Universal C Runtime",
						"Implementa printf, malloc e a biblioteca C padrão.",
					),
					node(
						"k32",
						[250, 134, 360, 44],
						"2. kernel32.dll / kernelbase.dll",
						"API Win32",
						"Traduz chamadas Win32 de alto nível para APIs nativas.",
					),
					node(
						"ntdll",
						[250, 194, 360, 44],
						"3. ntdll.dll -> ntoskrnl.exe",
						"Stub de Syscall -> Kernel NT",
						"Única porta oficial de entrada para o kernel NT (Ring 0).",
						"accent",
					),
				],
				edges: [edge("app", "ucrt"), edge("ucrt", "k32"), edge("k32", "ntdll")],
			},
			{
				id: "linux",
				label: "Linux",
				nodes: [
					node(
						"app",
						[260, 18, 340, 54],
						"Programa C / Binário ELF",
						"Userland (Ring 3)",
						"Compilado contra glibc ou musl conforme a distribuição.",
						"hd",
					),
					node(
						"glibc",
						[110, 110, 270, 58],
						"glibc",
						"ptmalloc2 · ABI ampla",
						"Padrão em Debian, Ubuntu, Fedora e Arch.",
					),
					node(
						"musl",
						[480, 110, 270, 58],
						"musl",
						"mallocng · pilha 128 KB",
						"Minimalista e estática-friendly, padrão no Alpine Linux.",
					),
					node(
						"kern",
						[260, 204, 340, 56],
						"Kernel Linux (Ring 0)",
						"ABI de syscalls estável + seccomp",
						"Mantém compatibilidade histórica de syscalls; seccomp-bpf filtra chamadas por processo.",
						"accent",
					),
				],
				edges: [
					edge("app", "glibc"),
					edge("app", "musl"),
					edge("glibc", "kern"),
					edge("musl", "kern"),
				],
			},
			{
				id: "freebsd",
				label: "FreeBSD",
				...unixStack(
					"libc FreeBSD",
					"jemalloc · base integrada",
					"Versionada junto com o kernel na mesma árvore.",
					"Kernel FreeBSD",
					"Capsicum + ASLR/PIE",
					"cap_enter(2) restringe descritores abertos mesmo após comprometimento.",
				),
			},
			{
				id: "openbsd",
				label: "OpenBSD",
				...unixStack(
					"libc OpenBSD",
					"otto malloc · pinsyscalls",
					"Alocador endurecido e syscalls vinculadas a endereços permitidos.",
					"Kernel OpenBSD",
					"pledge(2) + unveil(2) + W^X",
					"Proíbe páginas simultaneamente graváveis e executáveis por padrão.",
				),
			},
			{
				id: "netbsd",
				label: "NetBSD",
				...unixStack(
					"libc NetBSD",
					"Base integrada portável",
					"Consistente entre dezenas de arquiteturas.",
					"Kernel NetBSD",
					"PaX MPROTECT + ASLR",
					"Proteções PaX nativas endurecem memória e execução de código.",
				),
			},
			{
				id: "illumos",
				label: "illumos",
				...unixStack(
					"libc.so.1",
					"Única interface suportada",
					"No illumos, a ABI pública é a libc.so.1 e não números brutos de syscall.",
					"Kernel illumos",
					"Zones + privileges(7)",
					"Separação fina de privilégios por processo no kernel.",
				),
			},
		],
	});
})();
