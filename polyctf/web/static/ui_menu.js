(() => {
	"use strict";

	const { el, box, button } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	const ENTRIES = [
		{
			id: "campaign",
			glyph: "I",
			title: "Campanha / Trilhas",
			desc: "Trilhas multi-SO em níveis progressivos.",
			hash: "#select/campaign",
		},
		{
			id: "oneshot",
			glyph: "II",
			title: "Oneshot",
			desc: "Desafios completos de cerca de 20 minutos.",
			hash: "#select/oneshot",
		},
		{
			id: "academy",
			glyph: "III",
			title: 'Academia "Sun Tzu"',
			desc: "Doutrina, método e fundamentos do operador.",
			hash: "#academy",
		},
		{
			id: "almanac",
			glyph: "IV",
			title: "Almanaque",
			desc: "Referência técnica sem spoilers.",
			hash: "#almanac",
		},
		{
			id: "options",
			glyph: "V",
			title: "Opções",
			desc: "Tema e preferências locais.",
			hash: "#options",
		},
	];

	function entryButton(entry) {
		const btn = button("", "menu-btn", () => navigate(entry.hash), {
			"data-entry": entry.id,
		});
		btn.append(el("span", { class: "menu-glyph", "aria-hidden": "true" }, entry.glyph));
		btn.append(
			box(
				"span",
				{ class: "menu-text" },
				el("strong", null, entry.title),
				el("small", null, entry.desc),
			),
		);
		return btn;
	}

	/** Render the main menu into a container. */
	async function renderMenu(container) {
		const store = window.PolyStore;
		try {
			await store.refreshRuntime();
		} catch (_) {
			store.cache.runtime = { score: 0, solves: [], instances: [], attackbox: null };
		}
		const resume = store.resumeHash();
		const cont = button("", "menu-btn menu-continue", () => resume && navigate(resume), {
			"data-entry": "continue",
		});
		cont.append(el("span", { class: "menu-glyph", "aria-hidden": "true" }, "▶"));
		cont.append(
			box(
				"span",
				{ class: "menu-text" },
				el("strong", null, "Continuar"),
				el(
					"small",
					null,
					resume ? "Retomar a última operação." : "Nenhuma operação em andamento.",
				),
			),
		);
		cont.disabled = !resume;

		const nav = el("nav", { class: "menu-list", "aria-label": "Menu principal" });
		nav.append(cont, ...ENTRIES.map(entryButton));
		const score = `${store.cache.runtime.score} pts · ${store.cache.runtime.solves.length} níveis resolvidos`;
		container.append(
			box(
				"section",
				{ class: "screen screen-menu" },
				box(
					"header",
					{ class: "hero" },
					el("h1", null, "PolyCTF"),
					el("p", { class: "muted" }, "Orquestrador local offline de CTF multi-SO"),
					el("span", { class: "pill pill-ok" }, score),
				),
				nav,
			),
		);
		const first = nav.querySelector("button:not([disabled])");
		if (first) first.focus();
	}

	window.PolyMenu = { render: renderMenu };
})();
