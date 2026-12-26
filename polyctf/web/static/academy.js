(() => {
	"use strict";

	const { el, box, button, bindRovingKeys } = window.PolyAPI;
	const { modules } = window.PolyAcademyData;
	const { renderDiagram } = window.PolyAcademySvg;
	const {
		renderGlossText,
		extractGlossaryTerms,
		getActiveGraph,
		loadArticle,
		renderTermsSection,
		renderConnectionsSection,
	} = window.PolyAcademyHelpers;

	function renderAcademy(root, opts) {
		const router = (opts && opts.router) || window.PolyRouter;
		const list = Array.isArray(modules) ? modules : [];
		const wrap = box("screen-academy");

		const topBar = box("screen-header", [
			button("← Menu", () => router.navigate("#menu"), "btn btn-ghost"),
			el("h1", {}, "Academia PolyCTF"),
			button(
				"Jornada 0: Terminal Sun Tzu →",
				() => router.navigate("#prologue"),
				"btn btn-primary",
			),
		]);
		const intro = el(
			"p",
			{ class: "subtitle" },
			"Mapas visuais interativos combinados com artigos completos em Markdown para cada camada.",
		);
		const tabs = el("div", {
			class: "ac-tabs",
			role: "tablist",
			"aria-label": "Módulos da Academia",
		});
		const subTabs = el("div", {
			class: "ac-subtabs",
			role: "tablist",
			"aria-label": "Visões do módulo",
		});
		const stage = box("ac-stage");

		const panelBadge = el("span", { class: "badge" }, "");
		const panelTitle = el("h3", { class: "ac-panel-title" }, "");
		const panelSub = el("p", { class: "ac-panel-sub" }, "");
		const panelBody = box("ac-panel-body");
		const termsChips = box("ac-related-chips");
		const linksTitle = el("h4", { class: "ac-panel-sec-title" }, "Conexões no diagrama");
		const linksChips = box("ac-related-chips");
		const linksSec = box("ac-panel-section", [linksTitle, linksChips]);

		const panel = box("ac-panel", [
			box("ac-panel-meta", [panelBadge]),
			panelTitle,
			panelSub,
			panelBody,
			box("ac-panel-section", [
				el("h4", { class: "ac-panel-sec-title" }, "Termos relacionados"),
				termsChips,
			]),
			linksSec,
			box("ac-panel-footer", [
				button(
					"Abrir Almanaque e Glossário →",
					() => router.navigate("#almanac"),
					"btn btn-sm ac-gloss-link",
				),
			]),
		]);

		const articleTitle = el("h2", {}, "Artigo completo do módulo");
		const articleBody = box("ac-article-body");
		let articleOpen = true;
		const toggleBtn = button(
			"Recolher artigo",
			() => {
				articleOpen = !articleOpen;
				articleBody.hidden = !articleOpen;
				toggleBtn.textContent = articleOpen ? "Recolher artigo" : "Ler artigo completo";
			},
			"btn btn-sm",
		);
		const articleSec = box("ac-article-section", [
			box("ac-article-head", [articleTitle, toggleBtn]),
			articleBody,
		]);

		let activeMod = list[0];
		let activeVar = null;

		function highlightSvgNode(nodeId) {
			stage
				.querySelectorAll(".ac-node.is-active")
				.forEach((n) => n.classList.remove("is-active"));
			const target = nodeId && stage.querySelector(`[data-node="${nodeId}"]`);
			if (target) target.classList.add("is-active");
		}

		function onPickNode(n) {
			highlightSvgNode(n.id);
			showNodeDetail(n);
		}

		function showNodeDetail(n) {
			const graph = getActiveGraph(activeMod, activeVar);
			panelBadge.textContent = activeMod ? activeMod.title : "Academia";
			panelTitle.textContent = n.label || n.title || "";
			panelSub.textContent = n.sub || "";
			renderGlossText(panelBody, n.text || "", router);
			const nodeTerms = extractGlossaryTerms([n.text || ""]);
			renderTermsSection(
				termsChips,
				nodeTerms.length ? [n.text || ""] : graph.nodes.map((x) => x.text || ""),
				router,
			);
			renderConnectionsSection(linksSec, linksTitle, linksChips, graph, n, onPickNode);
		}

		function showOverview() {
			const graph = getActiveGraph(activeMod, activeVar);
			panelBadge.textContent = activeMod ? activeMod.title : "Academia";
			panelTitle.textContent = activeVar
				? activeVar.label
				: (activeMod && activeMod.title) || "";
			panelSub.textContent = (activeMod && activeMod.summary) || "";
			renderGlossText(
				panelBody,
				"Clique em qualquer bloco do diagrama ou escolha um item abaixo para inspecionar os detalhes. Termos destacados abrem o glossário diretamente.",
				router,
			);
			renderTermsSection(
				termsChips,
				graph.nodes.map((n) => n.text || ""),
				router,
			);
			renderConnectionsSection(linksSec, linksTitle, linksChips, graph, null, onPickNode);
		}

		function drawDiagram() {
			const src = activeVar || activeMod;
			const spec = {
				id: activeMod.id,
				svgId: activeMod.svgId,
				variant: activeVar ? activeVar.id : undefined,
				viewBox: src.viewBox || activeMod.viewBox || "0 0 860 320",
				rowLabels: src.rowLabels || activeMod.rowLabels || [],
				nodes: src.nodes || [],
				edges: src.edges || [],
			};
			stage.replaceChildren(renderDiagram(spec, (n) => showNodeDetail(n)));
			showOverview();
		}

		function selectModule(mod) {
			activeMod = mod;
			tabs.querySelectorAll(".pill").forEach((b) => {
				const on = b.dataset.mod === mod.id;
				b.classList.toggle("active", on);
				b.setAttribute("aria-selected", on ? "true" : "false");
			});
			subTabs.replaceChildren();
			if (mod.variants && mod.variants.length) {
				activeVar = mod.variants[0];
				mod.variants.forEach((v, idx) => {
					const vb = button(
						v.label,
						() => {
							activeVar = v;
							subTabs
								.querySelectorAll(".pill")
								.forEach((p) =>
									p.classList.toggle("active", p.dataset.var === v.id),
								);
							drawDiagram();
						},
						`pill${idx === 0 ? " active" : ""}`,
					);
					vb.dataset.var = v.id;
					subTabs.appendChild(vb);
				});
				bindRovingKeys(subTabs, ".pill", "horizontal");
			} else activeVar = null;
			drawDiagram();
			loadArticle(mod, articleTitle, articleBody, (id) => activeMod.id === id);
		}

		list.forEach((m, idx) => {
			const b = button(
				m.title,
				() => selectModule(m),
				`pill${idx === 0 ? " active" : ""}`,
			);
			b.dataset.mod = m.id;
			b.setAttribute("role", "tab");
			tabs.appendChild(b);
		});
		bindRovingKeys(tabs, ".pill", "horizontal");
		wrap.append(topBar, intro, tabs, subTabs, box("ac-layout", [stage, panel]), articleSec);
		root.replaceChildren(wrap);
		if (activeMod) selectModule(activeMod);
	}

	window.PolyAcademy = { render: renderAcademy, renderAcademy };
})();
