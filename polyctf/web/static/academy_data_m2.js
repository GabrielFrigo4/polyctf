(() => {
	"use strict";

	const { node: N, register } = window.PolyAcademyData;

	register({
		id: "m2",
		svgId: "svg-m2-topology",
		title: "Isolamento & Topologia",
		summary: "Cinco formas de isolar um alvo e a rede virtual local da arena.",
		nodes: [
			N(
				"vm",
				[20, 20, 160, 80],
				"VM (QEMU)",
				"kernel próprio",
				"Máquina virtual completa com kernel próprio. Maior isolamento e a única opção para Windows ou SOs diferentes do host.",
				"hd",
			),
			N(
				"zone",
				[190, 20, 160, 80],
				"illumos Zones",
				"nativo do kernel",
				"Zonas particionam um único kernel illumos, com privilégios limitados e rede virtual Crossbow.",
				"hd",
			),
			N(
				"jail",
				[360, 20, 160, 80],
				"FreeBSD Jails",
				"chroot ampliado",
				"Jails isolam processos, rede e sistema de arquivos sobre o kernel do host FreeBSD. VNET dá pilha de rede própria.",
				"hd",
			),
			N(
				"lxc",
				[530, 20, 160, 80],
				"Linux LXC/Incus",
				"namespaces + cgroups",
				"Contêiner de sistema com init próprio, isolado por namespaces, cgroups e capabilities do kernel Linux.",
				"hd",
			),
			N(
				"dock",
				[700, 20, 160, 80],
				"Docker / Podman",
				"contêiner de app",
				"Contêiner de aplicação: um processo principal numa imagem em camadas. Rootless no Podman reduz o risco.",
				"hd",
			),
			N(
				"own",
				[20, 125, 160, 46],
				"Kernel do convidado",
				"fronteira: hipervisor",
				"O exploit mira o kernel do convidado. Escapar da VM exigiria um bug no hipervisor, fora do escopo da arena.",
				"",
			),
			N(
				"shared",
				[190, 125, 670, 46],
				"Kernel compartilhado com o host",
				"fronteira: o próprio kernel",
				"Nos contêineres, o kernel é o do host. A segurança depende de namespaces, privilégios e filtros, não de hardware virtual.",
				"",
			),
			N(
				"net-a",
				[40, 235, 220, 70],
				"AttackBox",
				"descartável",
				"Contêiner descartável com as ferramentas do jogador. Só alcança o alvo pela rede virtual da arena.",
				"net",
			),
			N(
				"net-s",
				[330, 235, 220, 70],
				"Switch isolado",
				"arena net1, loopback",
				"Rede virtual local sem rota para a internet. O QEMU usa restrict=on e escuta apenas em 127.0.0.1.",
				"net",
			),
			N(
				"net-t",
				[620, 235, 220, 70],
				"Alvo",
				"VM ou contêiner",
				"O sistema vulnerável do desafio. Recebe tráfego apenas da AttackBox pela arena.",
				"net",
			),
		],
		edges: [
			["vm", "own"],
			["zone", "shared"],
			["jail", "shared"],
			["lxc", "shared"],
			["dock", "shared"],
			["net-a", "net-s"],
			["net-s", "net-t"],
		],
	});
})();
