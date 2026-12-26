(() => {
	"use strict";

	const { el, box, button, apiGet, bindRovingKeys } = window.PolyAPI;
	const { navigate } = window.PolyRouter;
	const {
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
	} = window.PolySelectData;

	function isaBadge(track, doctor) {
		const req = track.isa || track.arch;
		const hostArch = doctor && (doctor.arch || doctor.machine);
		if (!req && !hostArch) return null;
		if (req && hostArch && String(req).toLowerCase() !== String(hostArch).toLowerCase()) {
			return badge(`Emulação ISA: ${req} (host: ${hostArch})`, "pill-warn");
		}
		if (req) return badge(`ISA: ${req}`, "pill-ok");
		return null;
	}

	function trackCard(track, kind, doctor) {
		const prog = window.PolyStore.progress(track);
		const pct = prog.total ? Math.round((prog.done / prog.total) * 100) : 0;
		const coverImg = el("img", {
			src: `/api/tracks/${encodeURIComponent(track.id)}/cover.svg`,
			alt: "",
			class: "track-cover-thumb",
			loading: "lazy",
		});
		coverImg.addEventListener("error", () => {
			coverImg.hidden = true;
		});
		const osRow = box("div", { class: "os-icon-row" });
		(track.supported_oses || []).slice(0, 6).forEach((osId) => {
			osRow.append(osIconEl(osId));
		});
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
		const isa = isaBadge(track, doctor);
		if (isa) badges.append(isa);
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
			() => {
				window.PolyStore.playSfx("folderOpen");
				navigate(`#lobby/${track.id}`);
			},
			{ "aria-label": `Abrir lobby de ${track.codename}` },
		);
		return box(
			"article",
			{ class: "card track-card", "data-kind": kind },
			coverImg,
			box("div", { class: "row-between wrap" }, el("h2", null, track.codename), osRow),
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
		const [rawTracks, doctor] = await Promise.all([
			store.loadTracks(kind),
			apiGet("/api/doctor").catch(() => null),
			store.refreshRuntime().catch(() => null),
		]);
		const tracks = rawTracks.slice().sort(compareTracks);
		const state = { diff: "all" };
		const filters = el("div", {
			class: "filter-bar",
			role: "group",
			"aria-label": "Filtros de dificuldade",
		});
		const countEl = el("span", { class: "pill" }, "");
		const grid = el("div", { class: "grid" });

		const drawGrid = () => {
			const visible = tracks.filter((t) =>
				state.diff === "all" ? true : t.difficulty === state.diff,
			);
			countEl.textContent = `${visible.length} operação(ões)`;
			grid.replaceChildren();
			if (!visible.length) {
				grid.append(
					el("p", { class: "muted" }, "Nenhum item corresponde ao filtro atual."),
				);
				return;
			}
			visible.forEach((t) => grid.append(trackCard(t, kind, doctor)));
			bindRovingKeys(grid, ".btn-primary", "horizontal");
		};

		const drawFilters = () => {
			filters.replaceChildren();
			[
				["all", "Todos"],
				["sandbox", "Sandbox"],
				["tutorial", "Tutorial"],
				["easy", "Fácil"],
				["medium", "Médio"],
				["hard", "Difícil"],
			].forEach(([key, lbl]) => {
				const cls = state.diff === key ? "pill active" : "pill";
				filters.append(
					button(
						lbl,
						cls,
						() => {
							window.PolyStore.playSfx("click");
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
					countEl,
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
