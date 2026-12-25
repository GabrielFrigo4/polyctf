(() => {
	"use strict";

	const { el, box, button, api, bindRovingKeys } = window.PolyAPI;
	const { modules } = window.PolyAcademyData;
	const { renderDiagram } = window.PolyAcademySvg;
	const { createDocView } = window.PolyMD;

	const articleCache = new Map();

	function renderGlossText(container, text, router) {
		const fn = window.PolyGlossary && window.PolyGlossary.renderWithGlossary;
		if (typeof fn === "function") {
			fn(container, text || "", (key) =>
				router.navigate(`#almanac/${encodeURIComponent(key)}`),
			);
		} else {
			container.textContent = text || "";
		}
	}

	function extractGlossaryTerms(texts) {
		const findTerm = (window.PolyGlossary && window.PolyGlossary.findTerm) || (() => null);
		const re = /\[\[([^\]]+)\]\]/g;
		const seen = new Set();
		const out = [];
		texts.forEach((src) => {
			const str = String(src || "");
			let match;
			while ((match = re.exec(str)) !== null) {
				const raw = match[1];
				const [key, label] = raw.includes("|") ? raw.split("|", 2) : [raw, raw];
				const resolved = findTerm(key);
				const resolvedKey = (resolved && resolved.key) || key;
				const norm = resolvedKey.toLowerCase();
				if (seen.has(norm)) continue;
				seen.add(norm);
				out.push({
					key: resolvedKey,
					label: label || (resolved && resolved.label) || resolvedKey,
					short: (resolved && resolved.short) || "",
				});
			}
		});
		return out;
	}

	function getActiveGraph(mod, activeVar) {
		const nodes = (mod.nodes || []).concat(
			mod.fixed || [],
			activeVar && activeVar.nodes ? activeVar.nodes : [],
		);
		const edges = (mod.edges || []).concat(
			activeVar && activeVar.edges ? activeVar.edges : [],
		);
		return { nodes, edges };
	}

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
		const panelMeta = box("ac-panel-meta", [panelBadge]);
		const panelTitle = el("h3", { class: "ac-panel-title" }, "");
		const panelSub = el("p", { class: "ac-panel-sub" }, "");
		const panelBody = box("ac-panel-body");

		const termsChips = box("ac-related-chips");
		const termsSec = box("ac-panel-section", [
			el("h4", { class: "ac-panel-sec-title" }, "Termos relacionados"),
			termsChips,
		]);

		const linksTitle = el("h4", { class: "ac-panel-sec-title" }, "Conexões no diagrama");
		const linksChips = box("ac-related-chips");
		const linksSec = box("ac-panel-section", [linksTitle, linksChips]);

		const panelFooter = box("ac-panel-footer", [
			button(
				"Abrir Almanaque e Glossário →",
				() => router.navigate("#almanac"),
				"btn btn-sm ac-gloss-link",
			),
		]);

		const panel = box("ac-panel", [
			panelMeta,
			panelTitle,
			panelSub,
			panelBody,
			termsSec,
			linksSec,
			panelFooter,
		]);
		const layout = box("ac-layout", [stage, panel]);

		const articleTitle = el("h2", {}, "Artigo completo do módulo");
		let articleOpen = true;
		const articleBody = box("ac-article-body");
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
			if (!nodeId) return;
			const target = stage.querySelector(`[data-node="${nodeId}"]`);
			if (target) target.classList.add("is-active");
		}

		function renderTermsSection(texts) {
			termsChips.replaceChildren();
			const terms = extractGlossaryTerms(texts);
			if (!terms.length) {
				termsChips.appendChild(
					el(
						"p",
						{ class: "muted" },
						"Consulte o glossário completo para ver todos os termos técnicos.",
					),
				);
				return;
			}
			terms.slice(0, 6).forEach((t) => {
				const chip = button(
					t.label,
					() => router.navigate(`#almanac/${encodeURIComponent(t.key)}`),
					"pill",
				);
				if (t.short) chip.title = t.short;
				termsChips.appendChild(chip);
			});
		}

		function renderConnectionsSection(selectedNode) {
			linksChips.replaceChildren();
			const { nodes, edges } = getActiveGraph(activeMod, activeVar);
			const byId = new Map(nodes.map((n) => [n.id, n]));

			if (!selectedNode) {
				linksTitle.textContent = "Explorar blocos do diagrama";
				nodes.forEach((n) => {
					const chip = button(
						n.label || n.title || n.id,
						() => {
							highlightSvgNode(n.id);
							showNodeDetail(n);
						},
						"pill",
					);
					linksChips.appendChild(chip);
				});
				linksSec.hidden = !nodes.length;
				return;
			}

			linksTitle.textContent = "Conexões no diagrama";
			const neighborIds = new Set();
			const items = [];
			edges.forEach(([from, to]) => {
				if (from === selectedNode.id && byId.has(to) && !neighborIds.has(to)) {
					neighborIds.add(to);
					items.push({ dir: "→", node: byId.get(to) });
				} else if (to === selectedNode.id && byId.has(from) && !neighborIds.has(from)) {
					neighborIds.add(from);
					items.push({ dir: "←", node: byId.get(from) });
				}
			});
			if (!items.length) {
				linksChips.appendChild(
					el("p", { class: "muted" }, "Sem conexões diretas nesta visão."),
				);
				return;
			}
			items.forEach(({ dir, node }) => {
				const chip = button(
					`${dir} ${node.label || node.title || node.id}`,
					() => {
						highlightSvgNode(node.id);
						showNodeDetail(node);
					},
					"pill",
				);
				linksChips.appendChild(chip);
			});
		}

		function showNodeDetail(n) {
			panelBadge.textContent = activeMod ? activeMod.title : "Academia";
			panelTitle.textContent = n.label || n.title || "";
			panelSub.textContent = n.sub || "";
			renderGlossText(panelBody, n.text || "", router);
			const nodeTerms = extractGlossaryTerms([n.text || ""]);
			if (nodeTerms.length) {
				renderTermsSection([n.text || ""]);
			} else {
				const { nodes } = getActiveGraph(activeMod, activeVar);
				renderTermsSection(nodes.map((x) => x.text || ""));
			}
			renderConnectionsSection(n);
		}

		function showOverview() {
			panelBadge.textContent = activeMod ? activeMod.title : "Academia";
			panelTitle.textContent = activeVar
				? activeVar.label
				: activeMod
					? activeMod.title
					: "";
			panelSub.textContent = (activeMod && activeMod.summary) || "";
			renderGlossText(
				panelBody,
				"Clique em qualquer bloco do diagrama ou escolha um item abaixo para inspecionar os detalhes. Termos destacados abrem o glossário diretamente.",
				router,
			);
			const { nodes } = getActiveGraph(activeMod, activeVar);
			renderTermsSection(nodes.map((n) => n.text || ""));
			renderConnectionsSection(null);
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
						articleBody.replaceChildren(
							createDocView(md, { initialMode: "formatted" }),
						);
					}
				})
				.catch((err) => {
					articleBody.replaceChildren(
						el("p", { class: "muted" }, `Erro ao carregar artigo: ${err.message}`),
					);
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
			} else {
				activeVar = null;
			}
			drawDiagram();
			loadArticle(mod);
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

		wrap.append(topBar, intro, tabs, subTabs, layout, articleSec);
		root.replaceChildren(wrap);
		if (activeMod) selectModule(activeMod);
	}

	window.PolyAcademy = { render: renderAcademy, renderAcademy };
})();
