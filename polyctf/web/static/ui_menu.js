(() => {
	"use strict";

	const { el, box, bindRovingKeys, apiShutdown } = window.PolyAPI;

	function buildItems(lastOp) {
		return [
			{
				id: "continue",
				glyph: "▶",
				title: "Continuar",
				desc: lastOp ? `Retomar ${lastOp.codename || lastOp.id}` : "Nenhuma operação em andamento.",
				hash: lastOp ? (lastOp.hash || `#op/${lastOp.id}/${lastOp.osId || "debian"}/${lastOp.level || 1}`) : null,
				disabled: !lastOp,
			},
			{
				id: "campaign",
				glyph: "I",
				title: "Trilhas",
				desc: "Trilhas multi-sistema operacional em níveis progressivos.",
				hash: "#select/campaign",
			},
			{
				id: "oneshot",
				glyph: "II",
				title: "Desafios",
				desc: "Desafios completos e verificáveis por camada e dificuldade.",
				hash: "#select/oneshot",
			},
			{
				id: "academy",
				glyph: "III",
				title: "Academia",
				desc: "Mapas visuais, artigos completos e terminal prático Sun Tzu.",
				hash: "#academy",
			},
			{
				id: "almanac",
				glyph: "IV",
				title: "Almanaque",
				desc: "Glossário, sistemas, ferramentas e manuais em Markdown.",
				hash: "#almanac",
			},
			{
				id: "options",
				glyph: "V",
				title: "Opções",
				desc: "Diagnóstico, teste de ambiente, tema e preferências.",
				hash: "#options",
			},
			{
				id: "exit",
				glyph: "VI",
				title: "Sair",
				desc: "Encerrar o servidor local com segurança.",
				action: "shutdown",
			},
		];
	}

	function renderMenu(root, opts) {
		const store = (opts && opts.store) || window.PolyStore;
		const router = (opts && opts.router) || window.PolyRouter;
		const snap = store.get();
		const lastOp = store.loadLastOp();
		const wrap = box("screen-menu");

		const hero = box("hero", [
			el("h1", { class: "title-glow" }, "POLYCTF"),
			el("p", { class: "subtitle" }, "Orquestrador local offline de captura de bandeira multi-sistema"),
			el(
				"div",
				{ class: "hero-stats" },
				`${snap.progress.total_points || 0} pts · ${snap.progress.solved_count || 0} níveis resolvidos`,
			),
		]);

		const list = el("nav", { class: "menu-list", "aria-label": "Menu principal" });
		let armedExit = false;

		buildItems(lastOp).forEach((item) => {
			const descEl = el("span", { class: "menu-desc" }, item.desc);
			const btn = el(
				"button",
				{
					type: "button",
					class: `menu-btn${item.disabled ? " is-disabled" : ""}`,
					"data-menu-id": item.id,
				},
				[
					el("span", { class: "menu-glyph", "aria-hidden": "true" }, item.glyph),
					el("span", { class: "menu-copy" }, [el("span", { class: "menu-title" }, item.title), descEl]),
				],
			);
			if (item.disabled) {
				btn.disabled = true;
			} else if (item.action === "shutdown") {
				btn.addEventListener("click", async () => {
					if (!armedExit) {
						armedExit = true;
						descEl.textContent = "Clique novamente ou aperte Enter para encerrar o servidor.";
						btn.classList.add("is-armed");
						return;
					}
					descEl.textContent = "Encerrando servidor local...";
					btn.disabled = true;
					await apiShutdown();
				});
			} else {
				btn.addEventListener("click", () => router.navigate(item.hash));
			}
			list.appendChild(btn);
		});

		bindRovingKeys(list, ".menu-btn:not(:disabled)", "vertical");
		wrap.append(hero, list);
		root.replaceChildren(wrap);
		const first = list.querySelector(".menu-btn:not(:disabled)");
		if (first) first.focus();
	}

	window.PolyMenu = { render: renderMenu, renderMenu };
})();
