(() => {
	"use strict";

	const { el, box, button, bindRovingKeys } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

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

	function trackCard(track, kind) {
		const prog = window.PolyStore.progress(track);
		const pct = prog.total ? Math.round((prog.done / prog.total) * 100) : 0;
		const badges = box("div", { class: "badge-row" });
		if (track.difficulty && DIFF_LABELS[track.difficulty]) {
			badges.append(
				badge(DIFF_LABELS[track.difficulty], `tag-diff tag-diff-${track.difficulty}`),
			);
		}
		(track.focus || []).forEach((tag) => {
			if (FOCUS_LABELS[tag]) badges.append(badge(FOCUS_LABELS[tag], "tag-focus"));
		});
		const infra = track.infra || {};
		if (infra.hosting && HOST_LABELS[infra.hosting])
			badges.append(badge(HOST_LABELS[infra.hosting], "tag-env"));
		if (infra.craft && CRAFT_LABELS[infra.craft])
			badges.append(badge(CRAFT_LABELS[infra.craft], "tag-env"));
		if (infra.lifecycle && LIFE_LABELS[infra.lifecycle])
			badges.append(badge(LIFE_LABELS[infra.lifecycle], "tag-env"));
		if (track.has_dossier) badges.append(badge("Dossiê", "tag-res"));
		if (track.has_almanac) badges.append(badge("Almanaque", "tag-res"));
		if (track.has_verifier) badges.append(badge("Verificador Automático", "tag-res"));
		const bar = el("progress", {
			class: "meter",
			max: Math.max(prog.total, 1),
			value: prog.done,
			"aria-label": "Progresso",
		});
		const open = button(
			"Abrir Lobby",
			"btn-primary",
			() => navigate(`#lobby/${track.id}`),
			{ "aria-label": `Abrir lobby de ${track.codename}` },
		);
		return box(
			"article",
			{ class: "card track-card", "data-kind": kind },
			el("h2", null, track.codename),
			el(
				"p",
				{ class: "muted" },
				track.summary || track.description || "Sem resumo disponível.",
			),
			badges,
			box(
				"div",
				{ class: "progress-row" },
				bar,
				el("span", { class: "muted" }, `${prog.done}/${prog.total} (${pct}%)`),
			),
			open,
		);
	}

	async function renderSelect(container, params) {
		const kind = params.kind === "oneshot" ? "oneshot" : "campaign";
		const store = window.PolyStore;
		const [rawTracks] = await Promise.all([
			store.loadTracks(kind),
			store.refreshRuntime().catch(() => null),
		]);
		const tracks = rawTracks.slice().sort(compareTracks);
		const state = { diff: "all" };
		const filters = el("div", {
			class: "filter-bar",
			role: "group",
			"aria-label": "Filtros de dificuldade",
		});
		const grid = el("div", { class: "grid" });

		const drawGrid = () => {
			const visible = tracks.filter((t) => {
				if (state.diff !== "all" && t.difficulty !== state.diff) return false;
				return true;
			});
			grid.replaceChildren();
			if (!visible.length) {
				grid.append(
					el("p", { class: "muted" }, "Nenhum item corresponde ao filtro atual."),
				);
				return;
			}
			visible.forEach((t) => grid.append(trackCard(t, kind)));
			bindRovingKeys(grid, ".btn-primary", "horizontal");
		};

		const drawFilters = () => {
			filters.replaceChildren();
			const diffs = [
				["all", "Todos"],
				["sandbox", "Sandbox"],
				["tutorial", "Tutorial"],
				["easy", "Fácil"],
				["medium", "Médio"],
				["hard", "Difícil"],
			];
			diffs.forEach(([key, lbl]) => {
				const cls = state.diff === key ? "pill active" : "pill";
				filters.append(
					button(
						lbl,
						cls,
						() => {
							state.diff = key;
							drawFilters();
							drawGrid();
						},
						{ "aria-pressed": state.diff === key ? "true" : "false" },
					),
				);
			});
			bindRovingKeys(filters, ".pill", "horizontal");
		};

		container.append(
			box(
				"section",
				{ class: "screen" },
				box(
					"header",
					{ class: "screen-head" },
					button("← Menu", "btn-ghost", () => navigate("#menu")),
					el("h1", null, TITLES[kind]),
				),
				filters,
				buildLegend(),
				grid,
			),
		);
		drawFilters();
		drawGrid();
	}

	window.PolySelect = { render: renderSelect };
})();
