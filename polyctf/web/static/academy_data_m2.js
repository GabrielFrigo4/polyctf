(() => {
	"use strict";

	const { node, edge, register } = window.PolyAcademyData;

	register({
		id: "m2",
		svgId: "svg-m2-frontend",
		title: "2. Frontend",
		summary:
			"Tudo no navegador está sob controle do usuário: DOM, cookies, estado e política de conteúdo.",
		viewBox: "0 0 860 320",
		nodes: [
			node(
				"browser",
				[260, 18, 340, 52],
				"Navegador (Ambiente Não Confiável)",
				"DevTools · Rede · Storage · Cookies",
				"Qualquer validação feita apenas em HTML, CSS ou JavaScript pode ser contornada enviando a requisição direto à API.",
				"hd",
			),
			node(
				"dom",
				[30, 114, 185, 76],
				"DOM & XSS",
				"DOM seguro vs HTML bruto",
				"Concatenar texto do usuário em HTML abre [[XSS]]. Use APIs puras do DOM (`createElement` + `textContent`) e política [[CSP]] restrita.",
			),
			node(
				"cookies",
				[235, 114, 185, 76],
				"Cookies & Sessão",
				"HttpOnly · Secure · SameSite",
				"Sessões sem assinatura HMAC ou sem `HttpOnly` e `SameSite` permitem manipulação de papel no cliente ou roubo por script.",
			),
			node(
				"csrf",
				[440, 114, 185, 76],
				"CSRF & Origem",
				"Tokens · Origin · Fetch-Site",
				"[[CSRF]] explora o envio automático de cookies por outros sites. Exija token anti-CSRF, cabeçalho `Sec-Fetch-Site` e `SameSite`.",
			),
			node(
				"logic",
				[645, 114, 185, 76],
				"Lógica no Cliente",
				"Preços, papéis e etapas",
				"Botões desabilitados no frontend ou cálculos de desconto no JS nunca substituem a validação no servidor.",
			),
			node(
				"rule",
				[140, 230, 580, 58],
				"Princípio Frontend: Trate o Navegador como Interface, Nunca como Fronteira de Segurança",
				"Valide estado, assinatura e autorização sempre no backend",
				"Audite o tráfego na aba Rede antes de presumir que uma trava visual protege o endpoint.",
				"accent",
			),
		],
		edges: [
			edge("browser", "dom"),
			edge("browser", "cookies"),
			edge("browser", "csrf"),
			edge("browser", "logic"),
		],
	});
})();
