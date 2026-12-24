(() => {
	"use strict";

	const h = (tag, attrs, text) => window.PolyAPI.el(tag, attrs, text);
	const DEFAULT_HINT = "Clique ou use Enter/Espaço em um nó do diagrama para ver o resumo.";

	/**
	 * Renderiza a Academia: abas de modulos, diagrama SVG e painel lateral.
	 * @param {HTMLElement} container Elemento raiz a preencher.
	 * @returns {void}
	 */
	function render(container) {
		const data = window.PolyAcademyData;
		const state = { id: data.modules[0].id, variant: null };
		const root = h("section", { class: "academy", "aria-labelledby": "academy-title" });
		const tabs = h("div", {
			class: "ac-tabs",
			role: "tablist",
			"aria-label": "Módulos da Academia",
		});
		const variants = h("div", {
			class: "ac-variants",
			role: "group",
			"aria-label": "Sistema operacional",
		});
		const stage = h("div", { class: "ac-stage" });
		const panel = h("aside", { class: "ac-panel", "aria-live": "polite" });
		const title = h("h3", { class: "ac-panel-title" }, "Selecione um nó");
		const sub = h("p", { class: "ac-panel-sub" });
		const body = h("p", { class: "ac-panel-body" }, DEFAULT_HINT);
		panel.append(title, sub, body);

		const current = () => data.modules.find((m) => m.id === state.id);

		const select = (node) => {
			title.textContent = node.label;
			sub.textContent = node.sub || "";
			body.textContent = node.text;
		};

		const drawDiagram = () => {
			const mod = current();
			const svg = window.PolyAcademySvg.build(mod.id, select, { variant: state.variant });
			stage.replaceChildren(svg);
			title.textContent = mod.title;
			sub.textContent = mod.summary;
			body.textContent = DEFAULT_HINT;
		};

		const drawVariants = () => {
			const mod = current();
			variants.hidden = !mod.variants;
			variants.replaceChildren();
			if (!mod.variants) return;
			mod.variantOrder.forEach((key) => {
				const active = key === state.variant;
				const btn = h(
					"button",
					{
						type: "button",
						class: active ? "ac-chip is-active" : "ac-chip",
						"aria-pressed": active ? "true" : "false",
					},
					mod.variants[key].label,
				);
				btn.addEventListener("click", () => {
					state.variant = key;
					drawVariants();
					drawDiagram();
				});
				variants.appendChild(btn);
			});
		};

		const drawTabs = () => {
			tabs.replaceChildren();
			data.modules.forEach((m, i) => {
				const active = m.id === state.id;
				const tab = h(
					"button",
					{
						type: "button",
						role: "tab",
						class: active ? "ac-tab is-active" : "ac-tab",
						"aria-selected": active ? "true" : "false",
						"aria-controls": m.svgId,
					},
					`${i + 1}. ${m.title}`,
				);
				tab.addEventListener("click", () => {
					state.id = m.id;
					state.variant = m.variantOrder ? m.variantOrder[0] : null;
					drawTabs();
					drawVariants();
					drawDiagram();
				});
				tabs.appendChild(tab);
			});
		};

		const link = h(
			"a",
			{ class: "ac-cta", href: "#prologue" },
			"Começar pela Jornada 0: Sun Tzu →",
		);
		const head = h("header", { class: "ac-head" });
		head.append(
			h("h2", { id: "academy-title" }, "Academia PolyCTF"),
			h(
				"p",
				{ class: "ac-lead" },
				"Conheça o terreno antes da batalha: cinco mapas visuais dos sistemas Unix do laboratório.",
			),
			link,
		);
		const layout = h("div", { class: "ac-layout" });
		layout.append(stage, panel);
		root.append(head, tabs, variants, layout);
		container.replaceChildren(root);
		drawTabs();
		drawVariants();
		drawDiagram();
	}

	window.PolyAcademy = { render };
})();
