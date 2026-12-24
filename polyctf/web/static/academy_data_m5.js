(() => {
	"use strict";

	const { col, register } = window.PolyAcademyData;
	const tree = (x, id, head, htext, subs) =>
		col(x, id, head, htext, subs).map((n) => Object.assign(n, { w: 164 }));

	register({
		id: "m5",
		svgId: "svg-m5-hierarchy",
		title: "Hierarquia de Diretórios Unix",
		summary:
			"Mesmo nome de pasta, donos diferentes: onde cada SO guarda o que é seu e o que é de terceiros.",
		nodes: [].concat(
			tree(
				20,
				"lin",
				["Linux", "FHS + UsrMerge"],
				"Segue o FHS. Com UsrMerge, /bin, /sbin e /lib viram links para /usr/bin, /usr/sbin e /usr/lib.",
				[
					[
						"/bin → /usr/bin",
						"UsrMerge",
						"Em distribuições modernas /bin, /sbin e /lib são links simbólicos para /usr. Um único local para binários da base.",
					],
					[
						"/etc",
						"configuração",
						"Configuração do sistema e dos pacotes da distribuição, em um só diretório.",
					],
					[
						"/opt",
						"pacotes isolados",
						"Software de terceiros em árvore própria, como /opt/vendor, fora do controle do gerenciador da distribuição.",
					],
					[
						"/var, /run",
						"dados variáveis",
						"Estado, logs e sockets em tempo de execução. /run é tmpfs reiniciado a cada boot.",
					],
				],
			),
			tree(
				192,
				"fbsd",
				["FreeBSD", "base ≠ ports"],
				"A base fica em /bin, /sbin e /usr. Tudo o que vem de pacotes ou ports vai para /usr/local.",
				[
					[
						"/usr/local",
						"pacotes e ports",
						"Árvore dos pacotes (pkg) e ports, separada da base. Binários, bibliotecas e dados ficam nela.",
					],
					[
						"/usr/local/etc",
						"config de terceiros",
						"A configuração dos pacotes fica aqui e não em /etc, que é reservado à base.",
					],
					[
						"/etc",
						"config da base",
						"Somente a configuração do sistema-base, como rc.conf e login.conf.",
					],
					[
						"/boot, ZFS",
						"boot e datasets",
						"O loader e o kernel ficam em /boot. Instalações usam ZFS e ambientes de boot.",
					],
				],
			),
			tree(
				364,
				"obsd",
				["OpenBSD", "/ pequena"],
				"A base é minúscula e dividida em várias partições. Pacotes vão para /usr/local e a configuração do sistema fica em /etc.",
				[
					[
						"/usr/local",
						"pacotes",
						"Pacotes em /usr/local, como no FreeBSD. Não existe /opt no OpenBSD.",
					],
					[
						"/etc",
						"base e pacotes",
						"A configuração costuma ficar em /etc. Pacotes usam /etc ou /usr/local/share/examples.",
					],
					[
						"Partições da /",
						"layout em fatias",
						"O sistema nasce dividido em /, /usr, /var, /tmp e /home, cada uma com o seu limite.",
					],
					[
						"wxallowed, nosuid",
						"opções de montagem",
						"wxallowed vale só onde preciso (/usr/local). nosuid e nodev reduzem a superfície em /home, /tmp e /var.",
					],
				],
			),
			tree(
				536,
				"nbsd",
				["NetBSD", "pkgsrc"],
				"O pkgsrc instala em /usr/pkg, deixando /usr/local livre para o administrador. Base em /bin, /sbin e /usr.",
				[
					[
						"/usr/pkg",
						"prefixo pkgsrc",
						"Binários e bibliotecas do pkgsrc. É o prefixo padrão e a base nunca é tocada.",
					],
					[
						"/usr/pkg/etc",
						"config do pkgsrc",
						"A configuração dos pacotes e os scripts rc.d ficam sob o prefixo, longe da base.",
					],
					[
						"/usr/local",
						"livre",
						"Fica sem uso para o administrador. O pkgsrc não escreve nele.",
					],
					[
						"/etc",
						"config da base",
						"Configuração do sistema-base e rc.conf, como nos outros BSDs.",
					],
				],
			),
			tree(
				708,
				"ill",
				["illumos / SVR4", "origem do /opt"],
				"O /opt nasceu no SVR4: pacotes de terceiros ficavam em /opt/<nome>. O Linux herdou a ideia depois.",
				[
					[
						"/opt",
						"origem SVR4",
						"No SVR4 o /opt era o lugar dos pacotes de terceiros. O FHS do Linux adotou o conceito depois.",
					],
					[
						"/opt/ooce",
						"OmniOS",
						"O OmniOS instala o software adicional (OOCEpkgs) sob /opt/ooce, sem tocar o sistema-base.",
					],
					[
						"/opt/local",
						"pkgsrc (SmartOS)",
						"O pkgsrc da Joyent no SmartOS e em distros illumos usa /opt/local.",
					],
					[
						"/lib/svc, /var/svc",
						"SMF",
						"Manifestos e métodos de serviço do SMF ficam em /lib/svc e /var/svc.",
					],
				],
			),
		),
		edges: [],
	});
})();
