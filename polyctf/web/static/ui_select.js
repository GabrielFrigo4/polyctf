(() => {
	"use strict";

	const { el, box, button, bindRovingKeys } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	const TITLES = { campaign: "Trilhas", oneshot: "Desafios" };
	const DIFF_LABELS = { sandbox: "Sandbox", tutorial: "Tutorial", easy: "Fácil", medium: "Médio", hard: "Difícil" };
	const HOST_LABELS = { vps: "VPS", cloud: "Cloud", paas: "PaaS", shared: "Compartilhada", homelab: "Homelab" };
	const CRAFT_LABELS = { "ai-vibe": "Vibe-coded", "ai-assisted": "IA assistida", "handcrafted-dev": "Feito à mão", "artisan-sec": "Artesanal", "enterprise-sec": "Corporativo" };
	const LIFE_LABELS = { pet: "Pet", cattle: "Efêmero", drifted: "Drift" };
	const FOCUS_LABELS = {
		frontend: "Frontend",
		backend: "Backend",
		logic: "Lógica",
		os: "Sistema Operacional",
		binary: "Binário",
		fullstack: "Completo",
	};

	function badge(text, cls) {
		return el("span", { class: `pill ${cls || ""}`.trim() }, text);
	}

	function trackCard(track, kind) {
		const prog = window.PolyStore.progress(track);
		const pct = prog.total ? Math.round((prog.done / prog.total) * 100) : 0;
		const badges = box("div", { class: "badge-row" });
		if (track.difficulty && DIFF_LABELS[track.difficulty]) {
			badges.append(badge(DIFF_LABELS[track.difficulty], `badge-${track.difficulty}`));
		}
		const infra = track.infra || {};
		if (infra.hosting && HOST_LABELS[infra.hosting]) badges.append(badge(HOST_LABELS[infra.hosting]));
		if (infra.craft && CRAFT_LABELS[infra.craft]) badges.append(badge(CRAFT_LABELS[infra.craft]));
		if (infra.lifecycle && LIFE_LABELS[infra.lifecycle]) badges.append(badge(LIFE_LABELS[infra.lifecycle]));
		(track.focus || []).forEach((tag) => {
			if (FOCUS_LABELS[tag]) badges.append(badge(FOCUS_LABELS[tag], "badge-focus"));
		});
		if (track.has_dossier) badges.append(badge("Dossiê"));
		if (track.has_almanac) badges.append(badge("Almanaque"));
		if (track.has_verifier) badges.append(badge("Verificável", "pill-ok"));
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
			el("p", { class: "muted" }, track.summary),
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
		const [tracks] = await Promise.all([
			store.loadTracks(kind),
			store.refreshRuntime().catch(() => null),
		]);
		const state = { diff: "all", focus: "all" };
		const filters = el("div", {
			class: "filter-bar",
			role: "group",
			"aria-label": "Filtros de dificuldade",
		});
		const grid = el("div", { class: "grid" });

		const drawGrid = () => {
			const visible = tracks.filter((t) => {
				if (state.diff !== "all" && t.difficulty !== state.diff) return false;
				if (state.focus !== "all" && !(t.focus || []).includes(state.focus)) return false;
				return true;
			});
			grid.replaceChildren();
			if (!visible.length) {
				grid.append(el("p", { class: "muted" }, "Nenhum item corresponde ao filtro atual."));
				return;
			}
			visible.forEach((t) => grid.append(trackCard(t, kind)));
			bindRovingKeys(grid, ".btn-primary", "horizontal");
		};

		const drawFilters = () => {
			filters.replaceChildren();
			const diffs = [
				["all", "Todos"],
				["easy", "Fácil"],
				["medium", "Médio"],
				["hard", "Difícil"],
			];
			diffs.forEach(([key, lbl]) => {
				const cls = state.diff === key ? "ac-chip is-active" : "ac-chip";
				filters.append(
					button(lbl, cls, () => {
						state.diff = key;
						drawFilters();
						drawGrid();
					}),
				);
			});
			bindRovingKeys(filters, ".ac-chip", "horizontal");
		};

		const hasDiff = tracks.some((t) => t.difficulty);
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
				hasDiff ? filters : null,
				grid,
			),
		);
		if (hasDiff) drawFilters();
		drawGrid();
	}

	window.PolySelect = { render: renderSelect };
})();
