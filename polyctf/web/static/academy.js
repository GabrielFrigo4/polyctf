(() => {
	"use strict";

	const { el, box, button, bindRovingKeys } = window.PolyAPI;
	const { modules } = window.PolyAcademyData;
	const { renderDiagram } = window.PolyAcademySvg;
	const {
		getSubArticles, renderGlossText, extractGlossaryTerms, getActiveGraph,
		fitSvgViewport, fitAllMermaids, loadArticle, renderTermsSection, renderConnectionsSection,
	} = window.PolyAcademyHelpers;

	function setActiveTab(container, selector, key, attr) {
		container.querySelectorAll(selector).forEach((b) => {
			const on = b.dataset[attr] === key;
			b.classList.toggle("is-active", on);
			b.classList.toggle("active", on);
			b.setAttribute("aria-selected", on ? "true" : "false");
		});
	}

	function makeTabBtn(label, cls, attr, val, active, onClick) {
		const attrs = { type: "button", class: `${cls}${active ? " is-active active" : ""}`, role: "tab", "aria-selected": active ? "true" : "false" };
		attrs[`data-${attr}`] = val;
		const b = el("button", attrs, label);
		b.addEventListener("click", (ev) => { ev.preventDefault(); onClick(); });
		return b;
	}

	function closeAllModals() {
		document.querySelectorAll('[data-modal="true"]').forEach((n) => (typeof n._polyClose === "function" ? n._polyClose() : n.remove()));
	}

	function openFixedModal(title, contentNode, onClose, wide) {
		closeAllModals();
		const bg = el("div", { class: "poly-modal-backdrop", "data-modal": "true", role: "dialog", "aria-modal": "true", "aria-label": title });
		const dlg = el("div", { class: `poly-modal-dialog${wide ? " is-wide" : ""}` });
		let closed = false;
		const close = () => {
			if (closed) return;
			closed = true;
			document.removeEventListener("keydown", onKey);
			document.removeEventListener("poly:route", close);
			window.removeEventListener("hashchange", close);
			if (typeof onClose === "function") onClose();
			bg.remove();
		};
		const onKey = (ev) => { if (ev.key === "Escape") close(); };
		bg._polyClose = close;
		dlg.append(el("div", { class: "poly-modal-head" }, [el("strong", { class: "poly-modal-title" }, title), button("Fechar (Esc)", close, "btn btn-sm btn-primary")]), contentNode);
		bg.appendChild(dlg);
		bg.addEventListener("click", (ev) => { if (ev.target === bg) close(); });
		document.addEventListener("keydown", onKey);
		document.addEventListener("poly:route", close);
		window.addEventListener("hashchange", close);
		document.body.appendChild(bg);
		return close;
	}

	const MODULE_LABELS = { m0: "Exploração", m1: "Fundamentos", m2: "Front-end", m3: "Back-end", m4: "Sistemas", m5: "Binário" };

	function renderAcademy(root, opts) {
		const router = (opts && opts.router) || window.PolyRouter;
		const list = Array.isArray(modules) ? modules : [];
		const wrap = box("screen-academy academy-shell");
		const topBar = box("screen-header", [
			button("← Menu", () => router.navigate("#menu"), "btn btn-ghost"),
			el("h1", {}, "Academia PolyCTF"),
			button("Jornada 0: Terminal de Campo →", () => router.navigate("#prologue"), "btn btn-primary"),
		]);
		const tabs = el("div", { class: "ac-tabs", role: "tablist", "aria-label": "Módulos da Academia" });
		const subTabs = el("div", { class: "ac-variants", role: "tablist", "aria-label": "Visões do módulo" });

		const stage = box("ac-stage");
		const svgSlot = box("ac-svg-slot");
		const modalSvgSlot = box("poly-modal-svg-slot");
		const modalPanelSlot = box("poly-modal-panel-slot");
		let diagramOpen = false;

		const layout = box("ac-layout");
		const fsBtn = button("Tela cheia", () => {
			const cur = svgSlot.querySelector("svg");
			if (!cur) return;
			modalSvgSlot.replaceChildren(cur); modalPanelSlot.replaceChildren(panel); diagramOpen = true;
			openFixedModal("Diagrama em Tela Cheia", box("poly-modal-layout", [modalSvgSlot, modalPanelSlot]), () => {
				diagramOpen = false;
				const backSvg = modalSvgSlot.querySelector("svg");
				if (backSvg) { svgSlot.replaceChildren(backSvg); fitSvgViewport(backSvg, 18); }
				if (panel.parentElement !== layout) layout.appendChild(panel);
			}, true);
			fitSvgViewport(cur, 18);
		}, "btn btn-sm ac-fullscreen-btn");
		stage.append(box("ac-stage-bar", [fsBtn]), svgSlot);

		const panelBadge = el("span", { class: "badge" }, "");
		const panelTitle = el("h3", { class: "ac-panel-title" }, "");
		const panelSub = el("p", { class: "ac-panel-sub" }, "");
		const panelBody = box("ac-panel-body");
		const termsChips = box("ac-related-chips");
		const linksTitle = el("h4", { class: "ac-panel-sec-title" }, "Conexões no diagrama");
		const linksChips = box("ac-related-chips");
		const linksSec = box("ac-panel-section", [linksTitle, linksChips]);
		const panel = box("ac-panel", [
			box("ac-panel-col", [box("ac-panel-meta", [panelBadge]), panelTitle, panelSub, panelBody]),
			box("ac-panel-col", [box("ac-panel-section", [el("h4", { class: "ac-panel-sec-title" }, "Termos relacionados"), termsChips]), linksSec]),
			box("ac-panel-footer", [button("Abrir Almanaque e Glossário →", () => router.navigate("#almanac"), "btn btn-sm ac-gloss-link")]),
		]);
		layout.append(stage, panel);

		const articleTitle = el("h2", {}, "Artigo completo do módulo");
		const articleToolbar = box("ac-article-toolbar");
		const articleSubTabs = el("div", { class: "ac-article-subtabs", role: "tablist", "aria-label": "Sub-artigos do módulo" });
		const articleBody = box("ac-article-body");
		const artModalBody = box("poly-modal-body ac-art-modal-body");

		const maxBtn = button("Maximizar", () => {
			if (!articleOpen) {
				articleOpen = true; articleBody.hidden = false; articleSubTabs.hidden = false;
				articleSec.classList.remove("is-collapsed"); toggleBtn.textContent = "Recolher artigo";
			}
			artModalBody.replaceChildren(articleBody); artModalBody.scrollTop = 0;
			openFixedModal(articleTitle.textContent || "Artigo em Tela Cheia", artModalBody, () => {
				if (articleBody.parentElement !== articleSec) articleSec.appendChild(articleBody);
				fitAllMermaids(articleBody);
			}, true);
			fitAllMermaids(articleBody);
		}, "btn btn-sm ac-art-max-btn");

		let articleOpen = true;
		const toggleBtn = button("Recolher artigo", () => {
			articleOpen = !articleOpen;
			articleBody.hidden = !articleOpen;
			articleSubTabs.hidden = !articleOpen;
			articleSec.classList.toggle("is-collapsed", !articleOpen);
			toggleBtn.textContent = articleOpen ? "Recolher artigo" : "Ler artigo completo";
		}, "btn btn-sm");

		const articleSec = box("ac-article-section", [
			box("ac-article-head", [articleTitle, box("ac-article-actions", [articleToolbar, maxBtn, toggleBtn])]),
			articleSubTabs,
			articleBody,
		]);

		let activeMod = list[0];
		let activeVar = null;
		let activeSubArt = null;
		const svgRoot = () => (diagramOpen ? modalSvgSlot : svgSlot);
		const isCurrent = (id) => activeMod.id === id;

		function highlightSvgNode(nodeId) {
			const scope = svgRoot();
			scope.querySelectorAll(".ac-node.is-active").forEach((n) => n.classList.remove("is-active"));
			const target = nodeId && scope.querySelector(`[data-node="${nodeId}"]`);
			if (target) target.classList.add("is-active");
		}

		function onPickNode(n) {
			highlightSvgNode(n.id);
			const graph = getActiveGraph(activeMod, activeVar);
			panelBadge.textContent = activeMod ? activeMod.title : "Academia";
			panelTitle.textContent = n.label || n.title || "";
			panelSub.textContent = n.sub || "";
			renderGlossText(panelBody, n.text || "", router);
			const nodeTerms = extractGlossaryTerms([n.text || ""]);
			renderTermsSection(termsChips, nodeTerms.length ? [n.text || ""] : graph.nodes.map((x) => x.text || ""), router);
			renderConnectionsSection(linksSec, linksTitle, linksChips, graph, n, onPickNode);
		}

		function showOverview() {
			const graph = getActiveGraph(activeMod, activeVar);
			panelBadge.textContent = activeMod ? activeMod.title : "Academia";
			panelTitle.textContent = activeVar ? activeVar.label : (activeMod && activeMod.title) || "";
			panelSub.textContent = (activeMod && activeMod.summary) || "";
			renderGlossText(panelBody, "Clique em qualquer bloco do diagrama ou escolha um item abaixo para inspecionar os detalhes. Termos destacados abrem o glossário diretamente.", router);
			renderTermsSection(termsChips, graph.nodes.map((n) => n.text || ""), router);
			renderConnectionsSection(linksSec, linksTitle, linksChips, graph, null, onPickNode);
		}

		function drawDiagram() {
			const src = activeVar || activeMod;
			const spec = {
				id: activeMod.id, svgId: activeMod.svgId, variant: activeVar ? activeVar.id : undefined,
				viewBox: src.viewBox || activeMod.viewBox || "0 0 860 320",
				rowLabels: src.rowLabels || activeMod.rowLabels || [],
				nodes: src.nodes || [], edges: src.edges || [],
			};
			const svg = renderDiagram(spec, onPickNode);
			svgRoot().replaceChildren(svg);
			fitSvgViewport(svg, 18);
			showOverview();
		}

		function pickSubArticle(mod, sa) {
			activeSubArt = sa;
			setActiveTab(articleSubTabs, ".ac-chip", sa.id, "subart");
			loadArticle(mod, articleTitle, articleBody, isCurrent, articleToolbar, sa);
		}

		function selectModule(mod) {
			activeMod = mod;
			setActiveTab(tabs, ".ac-tab", mod.id, "mod");
			subTabs.replaceChildren();
			if (mod.variants && mod.variants.length) {
				subTabs.hidden = false;
				activeVar = mod.variants[0];
				mod.variants.forEach((v, idx) => {
					subTabs.appendChild(makeTabBtn(v.label, "ac-chip", "var", v.id, idx === 0, () => {
						activeVar = v;
						setActiveTab(subTabs, ".ac-chip", v.id, "var");
						drawDiagram();
						const subs = getSubArticles(mod.id);
						const match = subs.find((s) => s.variant === v.id) || subs[0];
						if (match && (!activeSubArt || activeSubArt.id !== match.id)) pickSubArticle(mod, match);
					}));
				});
				bindRovingKeys(subTabs, ".ac-chip", "horizontal");
			} else {
				subTabs.hidden = true;
				activeVar = null;
			}
			const subs = getSubArticles(mod.id);
			articleSubTabs.replaceChildren();
			activeSubArt = subs[0];
			subs.forEach((sa, idx) => articleSubTabs.appendChild(makeTabBtn(sa.label, "ac-chip", "subart", sa.id, idx === 0, () => pickSubArticle(mod, sa))));
			bindRovingKeys(articleSubTabs, ".ac-chip", "horizontal");
			drawDiagram();
			loadArticle(mod, articleTitle, articleBody, isCurrent, articleToolbar, activeSubArt);
		}

		list.forEach((m, idx) => tabs.appendChild(makeTabBtn(MODULE_LABELS[m.id] || m.title, "ac-tab", "mod", m.id, idx === 0, () => selectModule(m))));
		bindRovingKeys(tabs, ".ac-tab", "horizontal");
		wrap.append(topBar, tabs, subTabs, layout, articleSec);
		root.replaceChildren(wrap);
		if (activeMod) selectModule(activeMod);
	}

	window.PolyAcademy = { render: renderAcademy, renderAcademy, closeAllModals };
})();
