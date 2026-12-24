(() => {
	"use strict";

	const { el, box, button } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	const TITLES = { campaign: "Campanha / Trilhas", oneshot: "Oneshot" };

	function badge(text, cls) {
		return el("span", { class: `pill ${cls || ""}`.trim() }, text);
	}

	function trackCard(track, kind) {
		const prog = window.PolyStore.progress(track);
		const pct = prog.total ? Math.round((prog.done / prog.total) * 100) : 0;
		const badges = box("div", { class: "badge-row" });
		if (track.has_dossier) badges.append(badge("Dossiê"));
		if ((track.leak_files || []).length) badges.append(badge("Leaks"));
		if (track.has_almanac) badges.append(badge("Almanaque"));
		if (track.has_verifier) badges.append(badge("Verify", "pill-ok"));
		if (track.style) badges.append(badge(track.style));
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

	/** Render the track-selection screen for a kind ("campaign" | "oneshot"). */
	async function renderSelect(container, params) {
		const kind = params.kind === "oneshot" ? "oneshot" : "campaign";
		const store = window.PolyStore;
		const [tracks] = await Promise.all([
			store.loadTracks(kind),
			store.refreshRuntime().catch(() => null),
		]);
		const grid = el("div", { class: "grid" });
		if (!tracks.length)
			grid.append(el("p", { class: "muted" }, "Nenhuma trilha disponível."));
		tracks.forEach((t) => grid.append(trackCard(t, kind)));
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
				grid,
			),
		);
	}

	window.PolySelect = { render: renderSelect };
})();
