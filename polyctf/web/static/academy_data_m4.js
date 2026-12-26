(() => {
	"use strict";

	const { node, edge, register } = window.PolyAcademyData;
	const { col, ecoNodes } = window.PolyAcademyM4;

	const permNodes = [
		node(
			"dac",
			[30, 20, 185, 56],
			"DAC & Octal",
			"dono · grupo · outros",
			"Notação octal (4=r, 2=w, 1=x): 0644 para leitura pública, 0600 para segredos, SUID (4xxx) e Sticky (1xxx).",
			"hd",
		),
		node(
			"mac",
			[235, 20, 185, 56],
			"MAC",
			"Política central",
			"Controle obrigatório acima do dono: SELinux (rótulos), AppArmor (perfis por caminho) e FreeBSD MAC.",
			"hd",
		),
		node(
			"cap",
			[440, 20, 185, 56],
			"Capabilities & Sandbox",
			"Privilégio mínimo",
			"Quebra o poder de root em fatias: Linux seccomp/caps, FreeBSD Capsicum, OpenBSD pledge/unveil, illumos privileges(7).",
			"hd",
		),
		node(
			"priv",
			[645, 20, 185, 56],
			"Privilege Separation",
			"Monitor + Worker",
			"Um processo pequeno retém privilégio e conversa via IPC estrito com workers isolados que lidam com a rede.",
			"hd",
		),
		node(
			"p1",
			[30, 110, 185, 54],
			"SUID / SGID / Sticky",
			"4xxx · 2xxx · 1xxx",
			"Bits especiais frequentemente auditados em escalação de privilégios local.",
		),
		node(
			"p2",
			[235, 110, 185, 54],
			"SELinux / AppArmor",
			"Confinamento",
			"Restringe o que um daemon pode ler mesmo se comprometido.",
		),
		node(
			"p3",
			[440, 110, 185, 54],
			"seccomp / pledge / Capsicum",
			"Filtro de syscalls",
			"Corta chamadas de sistema desnecessárias após a inicialização.",
		),
		node(
			"p4",
			[645, 110, 185, 54],
			"Windows ACL & AppContainer",
			"SIDs e integridade",
			"No Windows, permissões usam listas de controle de acesso (ACL), SIDs e níveis de integridade.",
		),
		node(
			"real",
			[110, 208, 640, 62],
			"Realismo PolyCTF: Falhas de Produção, Não Clichês",
			"Permissões frouxas + serviços superprivilegiados",
			"Procure chaves com 0644, scripts graváveis executados como root e ausência de isolamento antes de buscar exploits exóticos.",
			"accent",
		),
	];

	const dirNodes = [
		...col(115, "dlin", "Linux", "FHS + UsrMerge", "Padrão FHS moderno.", [
			["/bin -> /usr/bin", "UsrMerge", "Binários unificados em /usr/bin."],
			["/etc", "Configuração", "Configuração global da máquina."],
			["/opt", "Terceiros", "Aplicações isoladas."],
			["/var e /run", "Estado", "Logs, filas e sockets temporários."],
		]),
		...col(
			261,
			"dfbsd",
			"FreeBSD",
			"Base + /usr/local",
			"Separação rígida entre base e pacotes.",
			[
				["/bin, /usr/bin", "Base", "Mantidos pelo sistema operacional."],
				["/etc", "Config da base", "rc.conf e serviços nativos."],
				[
					"/usr/local/etc",
					"Config de pacotes",
					"Configuração de software instalado via pkg.",
				],
				["/var e ZFS", "Datasets", "Logs e snapshots ZFS nativos."],
			],
		),
		...col(
			407,
			"dobsd",
			"OpenBSD",
			"Partições rígidas",
			"Montagens com nosuid, nodev e wxallowed.",
			[
				["/bin, /usr/bin", "Base enxuta", "Auditoria centralizada."],
				["/etc", "Base + rc.d", "Configurações limpas e diretas."],
				["/usr/local", "Pacotes", "Aplicativos via pkg_add."],
				["mount flags", "nosuid / nodev", "Restrições diretas por partição."],
			],
		),
		...col(553, "dnbsd", "NetBSD", "pkgsrc", "Prefixo próprio para pacotes.", [
			["/bin, /usr/bin", "Base", "Sistema base enxuto."],
			["/etc", "Config da base", "rc.conf e scripts rc.d."],
			["/usr/pkg/etc", "Config pkgsrc", "Tudo do pkgsrc fica sob /usr/pkg."],
			["/var", "Estado", "Logs e dados variáveis."],
		]),
		...col(699, "dill", "illumos", "SVR4 / SMF", "Origem histórica do /opt.", [
			["/usr/bin", "Base SVR4", "Binários nativos do sistema."],
			["/etc", "Configuração", "Rede e políticas globais."],
			["/opt / /opt/ooce", "Pacotes extras", "OmniOS usa /opt/ooce; SmartOS /opt/local."],
			["/lib/svc, /var/svc", "SMF", "Manifestos e logs dos serviços SMF."],
		]),
	];

	register({
		id: "m4",
		svgId: "svg-m4-os",
		title: "4. Sistema Operacional",
		summary:
			"Ordem canônica (Windows => Linux => FreeBSD => OpenBSD => NetBSD => illumos), permissões e diretórios.",
		viewBox: "0 0 1000 356",
		variants: [
			{
				id: "ecosystem",
				label: "Ecossistema Multi-SO",
				rowLabels: [
					[12, 42, "SISTEMA"],
					[12, 98, "NÚCLEO/LIB"],
					[12, 154, "USERLAND"],
					[12, 210, "SERVIÇOS"],
					[12, 266, "ISOLAMENTO"],
					[12, 322, "PACOTES"],
				],
				nodes: ecoNodes,
				edges: [],
			},
			{
				id: "perms",
				label: "Permissões, Octal & PrivSep",
				viewBox: "0 0 860 300",
				nodes: permNodes,
				edges: [edge("dac", "mac"), edge("mac", "cap"), edge("cap", "priv")],
			},
			{
				id: "dirs",
				label: "Hierarquia de Diretórios Unix",
				viewBox: "0 0 860 310",
				rowLabels: [
					[12, 42, "SISTEMA"],
					[12, 98, "BINÁRIOS"],
					[12, 154, "CONFIG"],
					[12, 210, "TERCEIROS"],
					[12, 266, "ESTADO/BOOT"],
				],
				nodes: dirNodes,
				edges: [],
			},
		],
	});
})();
