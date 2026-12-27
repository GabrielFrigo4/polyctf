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
		RUNTIME_LABELS,
		badge,
		osIconEl,
		compareTracks,
		buildLegend,
	} = window.PolySelectData;

	function brandFor(track) {
		const id = track.primary_os || (track.supported_oses && track.supported_oses[0]) || "";
		if (window.PolyLobby && typeof window.PolyLobby.osBrandColor === "function") {
			return window.PolyLobby.osBrandColor(id);
		}
		return "#38bdf8";
	}

	function iconOrFallback(name, fallbackText) {
		if (window.PolyIcons && typeof window.PolyIcons.svg === "function") {
			const node = window.PolyIcons.svg(name, 16);
			if (node) return node;
		}
		return document.createTextNode(fallbackText);
	}

	function isaBadge(track, doctor) {
		const req =
			(track.target && track.target.constraints && track.target.constraints.min_isa) ||
			track.isa ||
			track.arch;
		const hostArch = doctor && (doctor.arch || doctor.machine);
		if (!req || String(req).toLowerCase() === "any") return null;
		const mismatch = hostArch && String(req).toLowerCase() !== String(hostArch).toLowerCase();
		const lbl = (window.PolySelectData && window.PolySelectData.formatIsa) ? window.PolySelectData.formatIsa(req) : String(req);
		const tip = hostArch ? `ISA: ${lbl} (host: ${hostArch})` : `ISA: ${lbl}`;
		return badge(lbl, mismatch ? "pill-warn" : "pill-ok", tip);
	}

	function cardStatusBadge(track, prog) {
		const rt = window.PolyStore.cache && window.PolyStore.cache.runtime;
		const active =
			rt && Array.isArray(rt.instances) && rt.instances.some((i) => i.track_id === track.id);
		if (prog.total > 0 && prog.done >= prog.total) return badge("Concluído", "pill-ok");
		if (prog.done > 0) return badge("Em Progresso", "pill-warn");
		if (active) return badge("Ativo", "pill-ok");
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
		coverImg.addEventListener("error", () => { coverImg.hidden = true; });
		const osRow = box("div", { class: "os-icon-row" });
		const allOses = track.supported_oses || [];
		allOses.slice(0, 6).forEach((osId) => osRow.append(osIconEl(osId)));
		if (allOses.length > 6) {
			osRow.append(
				el("span", { class: "pill pill-muted os-overflow-badge", title: allOses.slice(6).join(", ") }, `+${allOses.length - 6}`),
			);
		}
		const badges = box("div", { class: "badge-row" });
		const status = cardStatusBadge(track, prog);
		if (status) badges.append(status);
		if (track.difficulty && DIFF_LABELS[track.difficulty]) {
			badges.append(badge(DIFF_LABELS[track.difficulty], `tag-diff tag-diff-${track.difficulty}`));
		}
		(track.focus || []).forEach((tag) => {
			if (FOCUS_LABELS[tag]) badges.append(badge(FOCUS_LABELS[tag], "tag-focus"));
		});
		const infra = track.infra || {};
		if (infra.hosting && HOST_LABELS[infra.hosting]) badges.append(badge(HOST_LABELS[infra.hosting], "tag-env"));
		if (infra.craft && CRAFT_LABELS[infra.craft]) badges.append(badge(CRAFT_LABELS[infra.craft], "tag-env"));
		if (infra.lifecycle && LIFE_LABELS[infra.lifecycle]) badges.append(badge(LIFE_LABELS[infra.lifecycle], "tag-env"));
		const rtKey = String(track.runtime || "").toLowerCase();
		if (rtKey && rtKey !== "any" && RUNTIME_LABELS[rtKey]) {
			badges.append(badge(RUNTIME_LABELS[rtKey], "pill-muted", `Runtime: ${track.runtime}`));
		}
		const isa = isaBadge(track, doctor);
		if (isa) badges.append(isa);
		if (track.has_dossier) badges.append(badge("Dossiê", "tag-res"));
		if (track.has_almanac) badges.append(badge("Almanaque", "tag-res"));
		if (track.has_verifier) badges.append(badge("Verificador", "tag-res"));
		const bar = el("progress", { class: "meter", max: Math.max(prog.total, 1), value: prog.done, "aria-label": "Progresso" });
		const open = button(kind === "challenge" ? "Abrir Briefing" : "Abrir Trilha", "btn-primary", () => {
			window.PolyStore.playSfx("folderOpen");
			navigate(`#lobby/${track.id}`);
		}, { "aria-label": `Abrir ${track.codename}` });
		const card = box(
			"article",
			{ class: "card track-card track-card-themed", "data-kind": kind },
			coverImg,
			box("div", { class: "track-card-head" }, el("h2", null, track.codename), osRow),
			el("p", { class: "muted" }, track.summary || track.description || "Sem resumo disponível."),
			badges,
			box("div", { class: "progress-row" }, bar, el("span", { class: "muted" }, `${prog.done}/${prog.total} (${pct}%)`)),
			open,
		);
		card.style.setProperty("--theme-accent", brandFor(track));
		return card;
	}

	async function renderSelect(container, params) {
		const kind = params.kind === "challenge" ? "challenge" : "campaign";
		const store = window.PolyStore;
		const [rawTracks, doctor] = await Promise.all([
			store.loadTracks(kind),
			apiGet("/api/doctor").catch(() => null),
			store.refreshRuntime().catch(() => null),
		]);
		const tracks = rawTracks.slice().sort(compareTracks);
		const state = { diff: "all" };
		const filters = el("div", { class: "filter-bar", role: "group", "aria-label": "Filtros de dificuldade" });
		const countEl = el("span", { class: "pill" }, "");
		const grid = el("div", { class: "grid" });

		const drawGrid = () => {
			const visible = tracks.filter((t) => (state.diff === "all" ? true : t.difficulty === state.diff));
			countEl.textContent = `${visible.length} operação(ões)`;
			grid.replaceChildren();
			if (!visible.length) {
				grid.append(el("p", { class: "muted" }, "Nenhum item corresponde ao filtro atual."));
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
				filters.append(button(lbl, state.diff === key ? "pill active" : "pill", () => {
					window.PolyStore.playSfx("click");
					state.diff = key;
					drawFilters();
					drawGrid();
				}, { "aria-pressed": state.diff === key ? "true" : "false" }));
			});
			bindRovingKeys(filters, ".pill", "horizontal");
		};

		const backBtn = button("", "btn-ghost", () => navigate("#menu"));
		backBtn.append(iconOrFallback("arrowLeft", "←"), document.createTextNode(" Menu"));
		const sealText = kind === "challenge" ? "DESAFIOS · CASO ÚNICO" : "TRILHAS · CAMPANHA";
		const head = box(
			"header",
			{ class: "card select-dossier-head" },
			box("div", { class: "row-between wrap" }, backBtn, el("span", { class: "select-mode-seal" }, sealText)),
			box("div", { class: "row-between wrap" }, el("h1", null, TITLES[kind]), countEl),
		);

		container.append(box("section", { class: "screen" }, head, filters, buildLegend(), grid));
		drawFilters();
		drawGrid();
	}

	window.PolySelect = { render: renderSelect };
})();
