(() => {
	"use strict";

	const { el, api } = window.PolyAPI;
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

	function loadArticle(mod, articleTitle, articleBody, isCurrent) {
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
				if (isCurrent(mod.id)) {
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

	function renderTermsSection(container, texts, router) {
		container.replaceChildren();
		const terms = extractGlossaryTerms(texts);
		if (!terms.length) {
			container.appendChild(
				el(
					"p",
					{ class: "muted" },
					"Consulte o glossário completo para ver todos os termos técnicos.",
				),
			);
			return;
		}
		terms.slice(0, 6).forEach((t) => {
			const chip = el("button", { type: "button", class: "pill" }, t.label);
			chip.addEventListener("click", () =>
				router.navigate(`#almanac/${encodeURIComponent(t.key)}`),
			);
			if (t.short) chip.title = t.short;
			container.appendChild(chip);
		});
	}

	function renderConnectionsSection(
		linksSec,
		linksTitle,
		linksChips,
		graph,
		selectedNode,
		onPick,
	) {
		linksChips.replaceChildren();
		const { nodes, edges } = graph;
		const byId = new Map(nodes.map((n) => [n.id, n]));
		if (!selectedNode) {
			linksTitle.textContent = "Explorar blocos do diagrama";
			nodes.forEach((n) => {
				const chip = el(
					"button",
					{ type: "button", class: "pill" },
					n.label || n.title || n.id,
				);
				chip.addEventListener("click", () => onPick(n));
				linksChips.appendChild(chip);
			});
			linksSec.hidden = !nodes.length;
			return;
		}
		linksTitle.textContent = "Conexões no diagrama";
		const seen = new Set();
		const items = [];
		edges.forEach(([from, to]) => {
			if (from === selectedNode.id && byId.has(to) && !seen.has(to)) {
				seen.add(to);
				items.push({ dir: "→", node: byId.get(to) });
			} else if (to === selectedNode.id && byId.has(from) && !seen.has(from)) {
				seen.add(from);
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
			const chip = el(
				"button",
				{ type: "button", class: "pill" },
				`${dir} ${node.label || node.title || node.id}`,
			);
			chip.addEventListener("click", () => onPick(node));
			linksChips.appendChild(chip);
		});
	}

	window.PolyAcademyHelpers = {
		renderGlossText,
		extractGlossaryTerms,
		getActiveGraph,
		loadArticle,
		renderTermsSection,
		renderConnectionsSection,
	};
})();
