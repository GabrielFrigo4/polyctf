(() => {
	"use strict";

	const { node, edge, register } = window.PolyAcademyData;

	register({
		id: "m0",
		svgId: "svg-m0-ladder",
		title: "0. Escada de Exploração",
		summary:
			"Da superfície web ao binário: entenda a ordem natural de auditoria em 4 camadas.",
		viewBox: "0 0 860 320",
		nodes: [
			node(
				"l1",
				[40, 28, 175, 110],
				"1. Frontend",
				"Navegador e estado",
				"HTML, JavaScript, cookies, armazenamento local e validações no cliente. Falhas de confiança no navegador caem antes de tocar o servidor.",
				"hd",
			),
			node(
				"l2",
				[245, 28, 175, 110],
				"2. Backend",
				"API e regras de negócio",
				"Sessões, autorização ([[IDOR]]), roteamento de saída ([[SSRF]]), fluxos de pagamento e injeções. Grande parte dos incidentes reais nasce aqui.",
				"hd",
			),
			node(
				"l3",
				[450, 28, 175, 110],
				"3. Sistema Operacional",
				"Permissões e isolamento",
				"Usuários, octal, bits SUID, serviços, contêineres, [[Jail]], [[Zones]], DAC/MAC e separação de privilégios no sistema alvo.",
				"hd",
			),
			node(
				"l4",
				[655, 28, 175, 110],
				"4. Binário",
				"C, libc e memória",
				"Executáveis nativos, [[libc]], [[Syscall]], pilha, heap e mitigações ([[ASLR]], PIE, NX, Canary, seccomp / Capsicum / pledge / PaX / CFG). Etapa opcional ou avançada.",
				"hd",
			),
			node(
				"method",
				[160, 195, 540, 82],
				"Reconhecimento de Terreno",
				"Enumere de cima para baixo antes de tentar explorar",
				"Comece observando requisições HTTP e lógica de negócio; desça para o sistema operacional e para o binário somente quando a camada acima exigir.",
				"accent",
			),
		],
		edges: [edge("l1", "l2"), edge("l2", "l3"), edge("l3", "l4")],
	});
})();
