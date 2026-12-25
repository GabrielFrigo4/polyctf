(() => {
	"use strict";

	const { el, box, button, api, bindRovingKeys } = window.PolyAPI;
	const { modules } = window.PolyAcademyData;
	const { renderDiagram } = window.PolyAcademySvg;
	const renderWithGlossary = (window.PolyGlossary && window.PolyGlossary.renderWithGlossary) || ((node, txt) => { node.textContent = txt || ''; });
	const { createDocView } = window.PolyMD;

	const articleCache = new Map();

	function renderAcademy(root, opts) {
		const router = (opts && opts.router) || window.PolyRouter;
		const list = Array.isArray(modules) ? modules : [];
		const wrap = box("screen-academy");

		const topBar = box("screen-header", [
			button("← Menu", () => router.navigate("#menu"), "btn btn-ghost"),
			el("h1", {}, "Academia PolyCTF"),
			button("Jornada 0: Terminal Sun Tzu →", () => router.navigate("#prologue"), "btn btn-primary"),
		]);

		const intro = el(
			"p",
			{ class: "subtitle" },
			"Mapas visuais interativos combinados com artigos completos em Markdown para cada camada.",
		);

		const tabs = el("div", { class: "ac-tabs", role: "tablist", "aria-label": "Módulos da Academia" });
		const subTabs = el("div", { class: "ac-subtabs", role: "tablist", "aria-label": "Visões do módulo" });
		const stage = box("ac-stage");
		const panelTitle = el("h3", { class: "ac-panel-title" }, "");
		const panelSub = el("p", { class: "ac-panel-sub" }, "");
		const panelBody = box("ac-panel-body");
		const panel = box("ac-panel", [panelTitle, panelSub, panelBody]);
		const layout = box("ac-layout", [stage, panel]);

		const articleTitle = el("h2", {}, "Artigo completo do módulo");
		let articleOpen = true;
		const articleBody = box("ac-article-body");
		const toggleBtn = button("Recolher artigo", () => {
			articleOpen = !articleOpen;
			articleBody.hidden = !articleOpen;
			toggleBtn.textContent = articleOpen ? "Recolher artigo" : "Ler artigo completo";
		}, "btn btn-sm");
		const articleSec = box("ac-article-section", [
			box("ac-article-head", [articleTitle, toggleBtn]),
			articleBody,
		]);

		let activeMod = list[0];
		let activeVar = null;

		function showDetail(title, sub, text) {
			panelTitle.textContent = title;
			panelSub.textContent = sub || "";
			renderWithGlossary(panelBody, text || "");
		}

		function loadArticle(mod) {
			articleTitle.textContent = `Artigo: ${mod.title}`;
			if (articleCache.has(mod.id)) {
				articleBody.replaceChildren(
					createDocView(articleCache.get(mod.id), { initialMode: "formatted" }),
				);
				return;
			}
			articleBody.replaceChildren(el("p", { class: "muted" }, "Carregando artigo..."));
			api(`/api/academy/article/${encodeURIComponent(mod.id)}`)
				.then((data) => {
					const md = data.content || "";
					articleCache.set(mod.id, md);
					if (activeMod.id === mod.id) {
						articleBody.replaceChildren(createDocView(md, { initialMode: "formatted" }));
					}
				})
				.catch((err) => {
					articleBody.replaceChildren(el("p", { class: "muted" }, `Erro ao carregar artigo: ${err.message}`));
				});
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
			stage.replaceChildren(
				renderDiagram(spec, (n) => showDetail(n.title, n.sub, n.text)),
			);
			showDetail(
				activeVar ? `${activeMod.title} · ${activeVar.label}` : activeMod.title,
				activeMod.summary,
				"Clique em qualquer bloco do diagrama para inspecionar os detalhes ou leia o artigo completo abaixo.",
			);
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
					const vb = button(v.label, () => {
						activeVar = v;
						subTabs.querySelectorAll(".pill").forEach((p) => p.classList.toggle("active", p.dataset.var === v.id));
						drawDiagram();
					}, `pill${idx === 0 ? " active" : ""}`);
					vb.dataset.var = v.id;
					subTabs.appendChild(vb);
				});
				bindRovingKeys(subTabs, ".pill", "horizontal");
			} else {
				activeVar = null;
			}
			drawDiagram();
			loadArticle(mod);
		}

		list.forEach((m, idx) => {
			const b = button(m.title, () => selectModule(m), `pill${idx === 0 ? " active" : ""}`);
			b.dataset.mod = m.id;
			b.setAttribute("role", "tab");
			tabs.appendChild(b);
		});
		bindRovingKeys(tabs, ".pill", "horizontal");

		wrap.append(topBar, intro, tabs, subTabs, layout, articleSec);
		root.replaceChildren(wrap);
		if (activeMod) selectModule(activeMod);
	}

	window.PolyAcademy = { render: renderAcademy, renderAcademy };
})();
