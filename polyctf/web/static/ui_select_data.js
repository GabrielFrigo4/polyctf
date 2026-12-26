(() => {
	"use strict";

	const { el, box } = window.PolyAPI;

	const TITLES = { campaign: "Trilhas", oneshot: "Desafios" };
	const DIFF_ORDER = { sandbox: 0, tutorial: 1, easy: 2, medium: 3, hard: 4 };
	const DIFF_LABELS = {
		sandbox: "Sandbox",
		tutorial: "Tutorial",
		easy: "Fácil",
		medium: "Médio",
		hard: "Difícil",
	};
	const HOST_LABELS = {
		vps: "VPS",
		cloud: "Nuvem",
		paas: "PaaS",
		shared: "Hospedagem Compartilhada",
		homelab: "Laboratório Local",
	};
	const CRAFT_LABELS = {
		"ai-vibe": "Prototipado por IA",
		"ai-assisted": "Assistido por IA",
		"handcrafted-dev": "Código Manual",
		"artisan-sec": "Endurecido Manualmente",
		"enterprise-sec": "Padrão Corporativo",
	};
	const LIFE_LABELS = {
		pet: "Servidor Persistente",
		cattle: "Instância Efêmera",
		drifted: "Configuração com Drift",
	};
	const FOCUS_LABELS = {
		frontend: "Frontend",
		backend: "Backend",
		logic: "Lógica",
		os: "Sistema Operacional",
		binary: "Binário",
		fullstack: "Full-Stack",
	};

	function badge(text, cls) {
		return el("span", { class: `pill ${cls || ""}`.trim() }, text);
	}

	function osIconEl(osId) {
		if (window.PolyOSIcons && typeof window.PolyOSIcons.icon === "function") {
			const node = window.PolyOSIcons.icon(osId, 16);
			if (node) return node;
		}
		const img = el("img", {
			src: `/os_icons/${encodeURIComponent(osId)}.svg`,
			alt: osId,
			title: osId,
			class: "os-icon-sm",
			loading: "lazy",
		});
		img.addEventListener("error", () => {
			img.hidden = true;
		});
		return img;
	}

	function compareTracks(a, b) {
		const da = Object.prototype.hasOwnProperty.call(DIFF_ORDER, a.difficulty)
			? DIFF_ORDER[a.difficulty]
			: 99;
		const db = Object.prototype.hasOwnProperty.call(DIFF_ORDER, b.difficulty)
			? DIFF_ORDER[b.difficulty]
			: 99;
		if (da !== db) return da - db;
		return String(a.codename || a.id || "").localeCompare(
			String(b.codename || b.id || ""),
			"pt-BR",
		);
	}

	function buildLegend() {
		const rows = [
			[
				"Dificuldade",
				"Sandbox / Tutorial / Fácil / Médio / Difícil",
				"tag-diff tag-diff-sandbox",
				"Única",
				"Nível geral de complexidade e escopo da missão (Sandbox aparece sempre primeiro).",
			],
			[
				"Camada / Foco",
				"Frontend, Backend, Lógica, Sistema Operacional, Binário, Full-Stack",
				"tag-focus",
				"Múltipla",
				"Superfície principal de ataque ou disciplina treinada.",
			],
			[
				"Perfil do Ambiente",
				"VPS, Nuvem, PaaS, Código Manual, Servidor Persistente, Drift...",
				"tag-env",
				"Múltipla",
				"Modelo de hospedagem, estilo de construção e ciclo de vida do alvo.",
			],
			[
				"Recursos Disponíveis",
				"Dossiê, Almanaque, Verificador Automático",
				"tag-res",
				"Múltipla",
				"Materiais de apoio integrados e validação automática de bandeira.",
			],
		];
		const tbody = el("tbody");
		rows.forEach(([family, sample, cls, card, desc]) => {
			tbody.append(
				el("tr", null, [
					el("td", null, el("strong", null, family)),
					el("td", null, badge(sample.split(",")[0].split("/")[0].trim(), cls)),
					el("td", null, card),
					el("td", null, desc),
				]),
			);
		});
		return el("details", { class: "card tag-legend" }, [
			el("summary", null, "Legenda das tags"),
			box(
				"div",
				{ class: "table-wrap" },
				el("table", { class: "matrix" }, [
					el(
						"thead",
						null,
						el("tr", null, [
							el("th", null, "Família"),
							el("th", null, "Cor"),
							el("th", null, "Cardinalidade"),
							el("th", null, "Significado"),
						]),
					),
					tbody,
				]),
			),
		]);
	}

	window.PolySelectData = {
		TITLES,
		DIFF_LABELS,
		HOST_LABELS,
		CRAFT_LABELS,
		LIFE_LABELS,
		FOCUS_LABELS,
		badge,
		osIconEl,
		compareTracks,
		buildLegend,
	};
})();
