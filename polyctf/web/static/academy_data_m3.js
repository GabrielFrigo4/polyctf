(() => {
	"use strict";

	const { node: N, register } = window.PolyAcademyData;

	register({
		id: "m3",
		svgId: "svg-m3-syscalls",
		title: "libc, syscalls & Exploitation",
		summary: "Escolha um SO: a mesma fronteira Userland → libc → Kernel muda de regras.",
		bands: [
			[10, 14, 860, 80, "Userland"],
			[10, 110, 860, 120, "libc"],
			[10, 246, 860, 110, "Kernel · Ring 0"],
		],
		fixed: [
			N(
				"u",
				[300, 28, 280, 50],
				"Programa alvo",
				"Userland, Ring 3",
				"Código do desafio em modo usuário. Cada chamada de libc ou syscall cruza a fronteira abaixo.",
				"hd",
			),
		],
		variants: {
			linux: {
				label: "Linux",
				nodes: [
					N(
						"glibc",
						[90, 140, 330, 70],
						"glibc",
						"ptmalloc2 · ABI aberta",
						"glibc usa ptmalloc2 (arenas, tcache, fastbins): alvo clássico de heap. A ABI é aberta e a libc pode ser estática (libc.a).",
						"",
					),
					N(
						"musl",
						[460, 140, 330, 70],
						"musl",
						"mallocng · pilha 128 KB",
						"musl usa mallocng, com metadados e checagens diferentes. Threads têm pilha padrão de 128 KB, bem menor que na glibc.",
						"",
					),
					N(
						"lk",
						[250, 270, 380, 60],
						"Kernel Linux",
						"ABI de syscalls estável",
						"O Linux mantém a ABI de syscalls estável. Binários estáticos chamam o kernel direto, sem libc.",
						"",
					),
				],
				edges: [
					["u", "glibc"],
					["u", "musl"],
					["glibc", "lk"],
					["musl", "lk"],
				],
			},
			freebsd: {
				label: "FreeBSD",
				nodes: [
					N(
						"fl",
						[250, 140, 380, 70],
						"libc FreeBSD",
						"jemalloc",
						"O alocador é o jemalloc, com classes de tamanho e runs. Técnicas de heap diferem do ptmalloc2.",
						"",
					),
					N(
						"fk",
						[250, 270, 380, 60],
						"Kernel FreeBSD",
						"libc + kernel juntos",
						"A libc é versionada com o kernel da base. A interface oficial passa pela libc.",
						"",
					),
				],
				edges: [
					["u", "fl"],
					["fl", "fk"],
				],
			},
			netbsd: {
				label: "NetBSD",
				nodes: [
					N(
						"nl",
						[250, 140, 380, 70],
						"libc NetBSD",
						"__RENAME",
						"Compatibilidade de símbolos por __RENAME: o nome exportado muda entre versões, o que importa ao procurar símbolos.",
						"",
					),
					N(
						"nk",
						[250, 270, 380, 60],
						"Kernel NetBSD",
						"PaX: MPROTECT, ASLR",
						"O PaX bloqueia páginas simultaneamente graváveis e executáveis (MPROTECT) e randomiza o espaço de endereços.",
						"",
					),
				],
				edges: [
					["u", "nl"],
					["nl", "nk"],
				],
			},
			illumos: {
				label: "illumos",
				nodes: [
					N(
						"il",
						[90, 140, 330, 70],
						"libc.so.1",
						"unificada, sem libc.a",
						"A libc.so.1 é única e não existe libc.a: não há binário estático puro com libc. O alocador padrão é o libumem.",
						"",
					),
					N(
						"iu",
						[460, 140, 330, 70],
						"libumem",
						"alocador com depuração",
						"O libumem é slab com cache por CPU e modo de depuração (UMEM_DEBUG). Padrões de heap próprios.",
						"",
					),
					N(
						"ik",
						[250, 270, 380, 60],
						"Kernel illumos",
						"ABI de syscalls instável",
						"A ABI de syscalls é instável: só a libc é a interface suportada, então exploits via syscall direta quebram entre versões.",
						"",
					),
				],
				edges: [
					["u", "il"],
					["il", "iu"],
					["il", "ik"],
				],
			},
			openbsd: {
				label: "OpenBSD",
				nodes: [
					N(
						"ol",
						[40, 140, 250, 70],
						"libc OpenBSD",
						"otto malloc · relink",
						"O otto malloc randomiza e protege o heap. A libc é reordenada a cada boot (relink aleatório), então offsets mudam.",
						"",
					),
					N(
						"om",
						[315, 140, 250, 70],
						"Pilha e mapas",
						"MAP_STACK · mimmutable(2)",
						"MAP_STACK restringe pilhas válidas e mimmutable(2) torna mapas imutáveis, barrando mprotect e remapeamentos.",
						"",
					),
					N(
						"ok",
						[590, 140, 250, 70],
						"pinsyscalls(2)",
						"syscalls só da libc",
						"O kernel só aceita syscalls vindas de endereços fixados na libc. Syscalls feitas pelo atacante falham.",
						"",
					),
					N(
						"od",
						[250, 270, 380, 60],
						"Rumo ao Data-Only",
						"DOP ou cadeia multi-bug",
						"Com essas travas, ROP e shellcode ficam raros. O atacante recorre a ataques só de dados (DOP) ou a várias falhas encadeadas.",
						"",
					),
				],
				edges: [
					["u", "ol"],
					["u", "om"],
					["u", "ok"],
					["ol", "od"],
					["om", "od"],
					["ok", "od"],
				],
			},
		},
		variantOrder: ["linux", "freebsd", "netbsd", "illumos", "openbsd"],
	});
})();
