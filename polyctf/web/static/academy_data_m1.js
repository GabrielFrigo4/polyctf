(() => {
	"use strict";

	const { node, edge, register } = window.PolyAcademyData;

	register({
		id: "m1",
		svgId: "svg-m1-host",
		title: "1. Fundamentos do Host",
		summary:
			"Como o PolyCTF roda offline no seu computador: hipervisores, VMs, contêineres e AttackBox livre.",
		viewBox: "0 0 860 340",
		nodes: [
			node(
				"host",
				[260, 18, 340, 52],
				"Seu Computador (Host)",
				"Linux · Windows · FreeBSD · OpenBSD · NetBSD · illumos · macOS",
				"O orquestrador sobe localmente em 127.0.0.1:7331 sem expor portas na rede local nem enviar dados para a internet.",
				"hd",
			),
			node(
				"vm",
				[30, 108, 240, 66],
				"Máquina Virtual (VM)",
				"KVM · WHPX · bhyve · vmm · NVMM · HVF",
				"Kernel próprio isolado pelo [[Hipervisor]]. Obrigatória para rodar outro sistema operacional (ex.: FreeBSD ou Windows dentro de Linux). No Windows Home usa QEMU + WHPX.",
			),
			node(
				"ctr",
				[310, 108, 240, 66],
				"Contêiner / Isolamento",
				"Incus · Podman · ocijail · Jails · Zones",
				"Compartilha o kernel do host (namespaces/cgroups no Linux; Jails/ocijail no FreeBSD; Zones/LX no illumos). Sobe em segundos e economiza memória.",
			),
			node(
				"nat",
				[590, 108, 240, 66],
				"Isolamento Nativo BSD/illumos",
				"Jails · Zones · pledge/unveil",
				"FreeBSD [[Jail]], OpenBSD pledge/unveil e illumos [[Zones]] oferecem isolamento nativo de kernel sem a sobrecarga de uma máquina virtual completa.",
			),
			node(
				"atk",
				[70, 224, 210, 68],
				"AttackBox (Escolha Livre)",
				"VM ou Contêiner (Classes 1-3)",
				"A estação de ataque não precisa ser sempre contêiner: você escolhe VM ou contêiner e o sistema convidado conforme a preferência e a classe recomendada.",
				"accent",
			),
			node(
				"sw",
				[325, 224, 210, 68],
				"Rede Isolada (Loopback)",
				"Switch virtual sem saída externa",
				"Conecta a AttackBox ao alvo em loopback isolado. Nenhum serviço vulnerável fica acessível fora do seu computador.",
			),
			node(
				"tgt",
				[580, 224, 210, 68],
				"Alvo Vulnerável",
				"VM, Contêiner ou Serviço Local",
				"Instância descartável com flags dinâmicas e verificação determinística. Pode ser recriada do zero em segundos.",
				"accent",
			),
		],
		edges: [
			edge("host", "vm"),
			edge("host", "ctr"),
			edge("host", "nat"),
			edge("atk", "sw"),
			edge("sw", "tgt"),
		],
	});
})();
