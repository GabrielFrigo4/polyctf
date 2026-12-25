(() => {
	"use strict";

	const { node, edge, register } = window.PolyAcademyData;

	register({
		id: "m3",
		svgId: "svg-m3-backend",
		title: "3. Backend",
		summary:
			"Onde vivem as regras de negócio: autenticação, autorização por objeto, egress e injeções.",
		viewBox: "0 0 860 320",
		nodes: [
			node(
				"api",
				[260, 18, 340, 52],
				"Servidor / API Backend",
				"Autenticação · Autorização · Estado",
				"Toda requisição precisa responder a três perguntas: quem chamou, se pode acessar aquele recurso e se a transição de estado é válida.",
				"hd",
			),
			node(
				"idor",
				[30, 114, 185, 76],
				"Autorização & IDOR",
				"Dono do recurso por ID",
				"[[IDOR]] ocorre quando a API confia no ID enviado pelo cliente sem verificar se o registro pertence ao usuário autenticado.",
			),
			node(
				"ssrf",
				[235, 114, 185, 76],
				"Egress & SSRF",
				"Parse canônico + allowlist",
				"[[SSRF]] nasce quando webhooks ou proxies buscam URLs sem parse canônico nem lista estrita de hosts permitidos.",
			),
			node(
				"biz",
				[440, 114, 185, 76],
				"Lógica de Negócio",
				"Invariantes e concorrência",
				"Transferências negativas, reuso de cupons e condições de corrida (TOCTOU) quebram o sistema sem nenhuma injeção clássica.",
			),
			node(
				"inj",
				[645, 114, 185, 76],
				"Injeções",
				"SQL · Comando · Template",
				"Misturar código e dados do usuário permite alterar consultas ou executar comandos. Use queries parametrizadas e argv sem shell.",
			),
			node(
				"def",
				[140, 230, 580, 58],
				"Princípio Backend: Negação por Padrão e Validação Canônica",
				"Nunca valide URLs ou caminhos por prefixo simples",
				"Centralize autorização, normalize entradas antes de checar e proteja operações críticas com transações atômicas.",
				"accent",
			),
		],
		edges: [
			edge("api", "idor"),
			edge("api", "ssrf"),
			edge("api", "biz"),
			edge("api", "inj"),
		],
	});
})();
