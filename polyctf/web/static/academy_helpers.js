(() => {
	"use strict";

	const { el, api } = window.PolyAPI;
	const { createDocView } = window.PolyMD;
	const articleCache = new Map();
	let activeReqToken = 0;

	const SUB_ARTICLES = {
		m0: [
			{ id: "m0", label: "Visão Geral" },
			{ id: "m0_1", label: "0.1 Triagem 5 Min" },
			{ id: "m0_2", label: "0.2 Quando Descer" },
			{ id: "m0_3", label: "0.3 Armadilhas Multi-SO" },
		],
		m1: [
			{ id: "m1", label: "Visão Geral" },
			{ id: "m1_1", label: "1.1 VM vs Contêiner" },
			{ id: "m1_2", label: "1.2 AttackBox & Loopback" },
			{ id: "m1_3", label: "1.3 Diagnóstico Multi-SO" },
		],
		m2: [
			{ id: "m2", label: "Visão Geral" },
			{ id: "m2_1", label: "2.1 Cookies e CSRF" },
			{ id: "m2_2", label: "2.2 XSS, CSP e DOM" },
			{ id: "m2_3", label: "2.3 Fluxos Multi-Etapa" },
		],
		m3: [
			{ id: "m3", label: "Visão Geral" },
			{ id: "m3_1", label: "3.1 IDOR e Autorização" },
			{ id: "m3_2", label: "3.2 SSRF e URL Canônica" },
			{ id: "m3_3", label: "3.3 TOCTOU e Injeções" },
		],
		m4: [
			{ id: "m4", label: "Visão Geral" },
			{ id: "m4_1", label: "4.1 DAC, MAC e PrivSep", variant: "perms" },
			{ id: "m4_2", label: "4.2 Diretórios e Serviços", variant: "dirs" },
			{ id: "m4_3", label: "4.3 Isolamento Nativo", variant: "ecosystem" },
			{ id: "os_linux", label: "OS: Linux (18)", variant: "ecosystem" },
			{ id: "os_windows", label: "OS: Windows", variant: "ecosystem" },
			{ id: "os_macos", label: "OS: macOS", variant: "ecosystem" },
			{ id: "os_bsds", label: "OS: BSDs (3)", variant: "ecosystem" },
			{ id: "os_illumos", label: "OS: illumos", variant: "ecosystem" },
		],
		m5: [
			{ id: "m5", label: "Visão Geral" },
			{ id: "m5_1", label: "5.1 libc & Syscalls", variant: "linux" },
			{ id: "m5_2", label: "5.2 Mitigações ELF/PE", variant: "windows" },
			{ id: "m5_3", label: "5.3 Sandboxing Syscalls", variant: "openbsd" },
		],
	};

	const getSubArticles = (modId) => SUB_ARTICLES[modId] || [{ id: modId, label: "Visão Geral" }];

	function renderGlossText(container, text, router) {
		const fn = window.PolyGlossary && window.PolyGlossary.renderWithGlossary;
		if (typeof fn === "function") fn(container, text || "", (key) => router.navigate(`#almanac/${encodeURIComponent(key)}`));
		else container.textContent = text || "";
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
				out.push({ key: resolvedKey, label: label || (resolved && resolved.label) || resolvedKey, short: (resolved && resolved.short) || "" });
			}
		});
		return out;
	}

	function getActiveGraph(mod, activeVar) {
		return {
			nodes: (mod.nodes || []).concat(mod.fixed || [], activeVar && activeVar.nodes ? activeVar.nodes : []),
			edges: (mod.edges || []).concat(activeVar && activeVar.edges ? activeVar.edges : []),
		};
	}

	function fitSvgViewport(svg, pad = 18) {
		if (!svg || typeof svg.getBBox !== "function") return;
		requestAnimationFrame(() => {
			try {
				const bb = svg.getBBox();
				if (bb.width > 0 && bb.height > 0) {
					svg.setAttribute("viewBox", `${Math.floor(bb.x - pad)} ${Math.floor(bb.y - pad)} ${Math.ceil(bb.width + pad * 2)} ${Math.ceil(bb.height + pad * 2)}`);
				}
			} catch (_) {
				return;
			}
			svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
			svg.removeAttribute("width");
			svg.removeAttribute("height");
		});
	}

	function fitAllMermaids(container) {
		if (container) container.querySelectorAll(".md-mermaid-svg, svg.ac-svg").forEach((svg) => fitSvgViewport(svg, 16));
	}

	function stabilizeScroll(keepY, bodyEl, prevH) {
		requestAnimationFrame(() => {
			const maxY = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
			const nextH = bodyEl.scrollHeight || 0;
			bodyEl.style.minHeight = nextH >= prevH || keepY <= maxY ? "" : `${Math.max(520, prevH)}px`;
			const targetY = Math.min(keepY, Math.max(0, document.documentElement.scrollHeight - window.innerHeight));
			if (Math.abs(window.scrollY - targetY) > 1) {
				try { window.scrollTo({ top: targetY, behavior: "instant" }); } catch (_) { window.scrollTo(0, targetY); }
			}
		});
	}

	function mountArticle(md, articleBody, toolbarSlot) {
		const docView = createDocView(md, { initialMode: "formatted" });
		if (toolbarSlot) {
			const tb = docView.querySelector(".md-toolbar");
			toolbarSlot.replaceChildren(...(tb ? [tb] : []));
		}
		articleBody.replaceChildren(docView);
		fitAllMermaids(articleBody);
	}

	function loadArticle(mod, articleTitle, articleBody, isCurrent, toolbarSlot, subArticle) {
		const artId = (subArticle && subArticle.id) || mod.id;
		const artLabel = subArticle && subArticle.id !== mod.id ? ` | ${subArticle.label}` : "";
		articleTitle.textContent = `Artigo: ${mod.title}${artLabel}`;
		const keepY = window.scrollY;
		const prevH = articleBody.offsetHeight || 520;
		articleBody.style.minHeight = `${Math.max(520, prevH)}px`;
		if (toolbarSlot) toolbarSlot.replaceChildren();
		const reqToken = ++activeReqToken;
		if (articleCache.has(artId)) {
			mountArticle(articleCache.get(artId), articleBody, toolbarSlot);
			stabilizeScroll(keepY, articleBody, prevH);
			return;
		}
		articleBody.replaceChildren(el("p", { class: "muted" }, "Carregando artigo..."));
		api(`/api/academy/article/${encodeURIComponent(artId)}`)
			.then((data) => {
				const md = data.content || "";
				articleCache.set(artId, md);
				if (reqToken === activeReqToken && isCurrent(mod.id)) {
					mountArticle(md, articleBody, toolbarSlot);
					stabilizeScroll(keepY, articleBody, prevH);
				}
			})
			.catch((err) => {
				if (reqToken === activeReqToken && isCurrent(mod.id)) {
					articleBody.style.minHeight = "";
					articleBody.replaceChildren(el("p", { class: "muted" }, `Erro ao carregar artigo: ${err.message}`));
					stabilizeScroll(keepY, articleBody, 0);
				}
			});
	}

	function renderTermsSection(container, texts, router) {
		container.replaceChildren();
		const terms = extractGlossaryTerms(texts);
		if (!terms.length) {
			container.appendChild(el("p", { class: "muted" }, "Consulte o glossário completo para ver todos os termos técnicos."));
			return;
		}
		terms.slice(0, 6).forEach((t) => {
			const chip = el("button", { type: "button", class: "pill" }, t.label);
			chip.addEventListener("click", () => router.navigate(`#almanac/${encodeURIComponent(t.key)}`));
			if (t.short) chip.title = t.short;
			container.appendChild(chip);
		});
	}

	function renderConnectionsSection(linksSec, linksTitle, linksChips, graph, selectedNode, onPick) {
		linksChips.replaceChildren();
		const { nodes, edges } = graph;
		const byId = new Map(nodes.map((n) => [n.id, n]));
		if (!selectedNode) {
			linksTitle.textContent = "Explorar blocos do diagrama";
			if (nodes.length > 12) {
				const sel = el("select", { class: "select-input", "aria-label": "Selecionar bloco do diagrama" });
				sel.appendChild(el("option", { value: "" }, `Escolher entre ${nodes.length} blocos...`));
				nodes.forEach((n) => sel.appendChild(el("option", { value: n.id }, n.label || n.title || n.id)));
				sel.addEventListener("change", () => { const f = byId.get(sel.value); if (f) onPick(f); });
				linksChips.appendChild(sel);
			} else {
				nodes.forEach((n) => {
					const chip = el("button", { type: "button", class: "pill" }, n.label || n.title || n.id);
					chip.addEventListener("click", () => onPick(n));
					linksChips.appendChild(chip);
				});
			}
			linksSec.hidden = !nodes.length;
			return;
		}
		linksTitle.textContent = "Conexões no diagrama";
		const seen = new Set();
		const items = [];
		edges.forEach(([from, to]) => {
			if (from === selectedNode.id && byId.has(to) && !seen.has(to)) { seen.add(to); items.push({ dir: "→", node: byId.get(to) }); }
			else if (to === selectedNode.id && byId.has(from) && !seen.has(from)) { seen.add(from); items.push({ dir: "←", node: byId.get(from) }); }
		});
		if (!items.length) { linksChips.appendChild(el("p", { class: "muted" }, "Sem conexões diretas nesta visão.")); return; }
		items.forEach(({ dir, node }) => {
			const chip = el("button", { type: "button", class: "pill" }, `${dir} ${node.label || node.title || node.id}`);
			chip.addEventListener("click", () => onPick(node));
			linksChips.appendChild(chip);
		});
	}

	window.PolyAcademyHelpers = {
		SUB_ARTICLES, getSubArticles, renderGlossText, extractGlossaryTerms,
		getActiveGraph, fitSvgViewport, fitAllMermaids, loadArticle,
		renderTermsSection, renderConnectionsSection,
	};
})();
