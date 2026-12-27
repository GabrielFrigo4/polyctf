(() => {
	"use strict";

	const { el, box, apiShutdown } = window.PolyAPI;
	let activeKeyHandler = null;
	let activeWheelHandler = null;
	let activeRouteCleanup = null;

	function detachMenuKeys() {
		if (activeKeyHandler) {
			document.removeEventListener("keydown", activeKeyHandler);
			activeKeyHandler = null;
		}
		if (activeWheelHandler) {
			document.removeEventListener("wheel", activeWheelHandler);
			activeWheelHandler = null;
		}
		if (activeRouteCleanup) {
			document.removeEventListener("poly:route", activeRouteCleanup);
			activeRouteCleanup = null;
		}
	}

	function buildItems(lastOp) {
		return [
			{
				id: "continue",
				glyph: "▶",
				title: "Continuar",
				desc: lastOp
					? `Retomar ${lastOp.codename || lastOp.id}`
					: "Nenhuma operação em andamento.",
				hash: lastOp
					? lastOp.hash ||
						`#op/${lastOp.id}/${lastOp.osId || "debian"}/${lastOp.level || 1}`
					: null,
				disabled: !lastOp,
			},
			{
				id: "campaign",
				glyph: "I",
				title: "Trilhas",
				desc: "Campanhas multi-sistema com progressão em níveis.",
				hash: "#select/campaign",
			},
			{
				id: "challenge",
				glyph: "II",
				title: "Desafios",
				desc: "Missões independentes e verificáveis por camada e dificuldade.",
				hash: "#select/challenge",
			},
			{
				id: "academy",
				glyph: "III",
				title: "Academia",
				desc: "Mapas visuais interativos, artigos técnicos e Terminal de Campo.",
				hash: "#academy",
			},
			{
				id: "almanac",
				glyph: "IV",
				title: "Almanaque",
				desc: "Glossário, matriz de sistemas, ferramentas e manuais em Markdown.",
				hash: "#almanac",
			},
			{
				id: "options",
				glyph: "V",
				title: "Opções",
				desc: "Diagnóstico do host, importação de pacotes, tema e sessão.",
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

	function moveFocus(list, delta) {
		const items = Array.from(list.querySelectorAll(".menu-btn:not(:disabled)"));
		if (!items.length) return;
		const cur = items.indexOf(document.activeElement);
		let next = 0;
		if (delta > 0) next = cur === -1 ? 0 : (cur + 1) % items.length;
		else next = cur === -1 ? items.length - 1 : (cur - 1 + items.length) % items.length;
		items[next].focus();
	}

	function attachMenuKeys(list) {
		detachMenuKeys();
		let lastWheel = 0;
		activeKeyHandler = (evt) => {
			if (!list.isConnected) {
				detachMenuKeys();
				return;
			}
			if (evt.altKey || evt.ctrlKey || evt.metaKey) return;
			const key = evt.key;
			if (key !== "ArrowDown" && key !== "ArrowUp" && key !== "Home" && key !== "End")
				return;
			const items = Array.from(list.querySelectorAll(".menu-btn:not(:disabled)"));
			if (!items.length) return;
			evt.preventDefault();
			if (key === "ArrowDown") moveFocus(list, 1);
			else if (key === "ArrowUp") moveFocus(list, -1);
			else if (key === "Home") items[0].focus();
			else if (key === "End") items[items.length - 1].focus();
		};
		activeWheelHandler = (evt) => {
			if (!list.isConnected) {
				detachMenuKeys();
				return;
			}
			if (evt.ctrlKey || evt.altKey || evt.metaKey) return;
			if (Math.abs(evt.deltaY) < 8) return;
			const now = Date.now();
			if (now - lastWheel < 120) return;
			lastWheel = now;
			moveFocus(list, evt.deltaY > 0 ? 1 : -1);
		};
		activeRouteCleanup = (evt) => {
			const routePath = evt && evt.detail && evt.detail.path;
			if (routePath && routePath !== "menu") {
				detachMenuKeys();
			}
		};
		document.addEventListener("keydown", activeKeyHandler);
		document.addEventListener("wheel", activeWheelHandler, { passive: true });
		document.addEventListener("poly:route", activeRouteCleanup);
	}

	function renderMenu(root, opts) {
		const store = (opts && opts.store) || window.PolyStore;
		const router = (opts && opts.router) || window.PolyRouter;
		const snap = store.get();
		const lastOp = store.loadLastOp();
		const wrap = box("screen-menu");

		const hero = box("hero", [
			el("h1", { class: "title-glow" }, "POLYCTF"),
			el(
				"p",
				{ class: "subtitle" },
				"Orquestrador local offline de captura de bandeira multi-sistema",
			),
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
					class: `menu-btn${item.disabled ? " is-disabled" : ""}${item.id === "continue" && !item.disabled ? " menu-continue" : ""}`,
					"data-menu-id": item.id,
				},
				[
					el("span", { class: "menu-glyph", "aria-hidden": "true" }, item.glyph),
					el("span", { class: "menu-copy" }, [
						el("span", { class: "menu-title" }, item.title),
						descEl,
					]),
				],
			);
			if (item.disabled) {
				btn.disabled = true;
			} else if (item.action === "shutdown") {
				btn.addEventListener("click", async () => {
					if (!armedExit) {
						armedExit = true;
						descEl.textContent =
							"Clique novamente ou aperte Enter para encerrar o servidor.";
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

		wrap.append(hero, list);
		root.replaceChildren(wrap);
		attachMenuKeys(list);
		const first = list.querySelector(".menu-btn:not(:disabled)");
		if (first) first.focus();
	}

	window.PolyMenu = { render: renderMenu, renderMenu };
})();
