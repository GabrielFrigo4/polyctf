(() => {
	"use strict";

	const { el, box, button } = window.PolyAPI;
	const alm = () => window.PolyAlmanacData || {};
	const termsList = () => (window.PolyGlossary && window.PolyGlossary.TERMS) || [];
	const SVG_IDS = new Set(["windows", "linux", "debian", "devuan", "ubuntu", "kali", "rocky", "almalinux", "fedora", "oraclelinux", "amazonlinux", "azurelinux", "arch", "artix", "alpine", "chimera", "gentoo", "void", "flatcar", "talos", "freebsd", "openbsd", "netbsd", "dragonfly", "nixos", "opensuse", "qubes", "slackware", "illumos", "omnios", "smartos", "openindiana", "macos"]);
	const MERMAID_MAP = { WIN: "windows", LNX: "linux", FBSD: "freebsd", OBSD: "openbsd", NBSD: "netbsd", ILL: "illumos" };
	const DIFF_FB = { sandbox: "Sandbox", tutorial: "Tutorial", easy: "Fácil", medium: "Médio", hard: "Difícil" };
	const RANK_FB = { sandbox: 0, tutorial: 1, easy: 2, medium: 3, hard: 4 };
	const FOCUS_FB = { frontend: "Frontend", backend: "Backend", logic: "Lógica", os: "SO", network: "Rede", binary: "Binário", elf: "ELF", sqli: "SQLi", ssrf: "SSRF", fullstack: "Full-Stack" };

	function renderIcon(name, size) {
		const s = Math.max(10, Math.min(32, Number(size) || 14));
		if (window.PolyIcons && typeof window.PolyIcons.svg === "function") return window.PolyIcons.svg(name, s);
		if (window.PolyUIIcons && typeof window.PolyUIIcons.uiIcon === "function") return window.PolyUIIcons.uiIcon(name, s);
		return el("span", { class: "ui-icon-fallback", "aria-hidden": "true" }, "");
	}

	function renderOsIconSafe(osId, size) {
		const s = Math.max(12, Math.min(64, Number(size) || 20));
		const key = String(osId || "").trim().toLowerCase();
		if (window.PolyOSIcons && typeof window.PolyOSIcons.renderOsIcon === "function") return window.PolyOSIcons.renderOsIcon(key, s);
		if (SVG_IDS.has(key)) return el("img", { src: `/os_icons/${key}.svg`, alt: key, title: key, width: s, height: s, class: `os-icon os-icon-${key}`, loading: "lazy", decoding: "async" });
		return el("span", { class: "badge" }, String(key || "OS").slice(0, 3).toUpperCase());
	}

	function closeAllModals() {
		document.querySelectorAll('[data-modal="true"]').forEach((n) => (typeof n._polyClose === "function" ? n._polyClose() : n.remove()));
	}

	function openReaderModal(title, badgeText, bodyNodes) {
		closeAllModals();
		let max = false;
		const bg = el("div", { class: "poly-modal-backdrop", "data-modal": "true", role: "dialog", "aria-modal": "true", "aria-label": title });
		const panel = el("div", { class: "poly-modal-dialog" });
		const close = () => {
			document.removeEventListener("keydown", onKey);
			document.removeEventListener("poly:route", close);
			window.removeEventListener("hashchange", close);
			bg.remove();
		};
		const onKey = (e) => { if (e.key === "Escape") close(); };
		bg._polyClose = close;
		const maxBtn = button("Maximizar", () => {
			max = !max; maxBtn.textContent = max ? "Restaurar" : "Maximizar";
			panel.classList.toggle("is-max", max); bg.classList.toggle("is-max", max);
		}, "btn btn-sm btn-ghost");
		const head = el("div", { class: "poly-modal-head" }, [
			el("div", { class: "poly-modal-title-wrap" }, [el("h2", { class: "poly-modal-title" }, title), badgeText ? el("span", { class: "badge" }, badgeText) : null].filter(Boolean)),
			el("div", { class: "poly-modal-actions" }, [maxBtn, button("Fechar (Esc)", close, "btn btn-sm btn-primary")]),
		]);
		panel.append(head, el("div", { class: "poly-modal-body" }, bodyNodes));
		bg.appendChild(panel);
		bg.addEventListener("click", (e) => { if (e.target === bg) close(); });
		document.addEventListener("keydown", onKey);
		document.addEventListener("poly:route", close);
		window.addEventListener("hashchange", close);
		document.body.appendChild(bg);
	}

	function buildArticleNodes(art) {
		const nodes = [
			el("p", { class: "alm-art-text" }, art.summary),
			el("div", {}, [el("h3", { class: "alm-art-h3" }, "Visão aprofundada"), el("p", { class: "muted alm-art-text" }, art.deepDive || art.architecture || "")]),
		];
		if (art.practice || art.notes) nodes.push(el("div", {}, [el("h3", { class: "alm-art-h3" }, "No laboratório"), el("p", { class: "muted alm-art-text" }, art.practice || art.notes)]));
		if (Array.isArray(art.mitigations) && art.mitigations.length) nodes.push(el("div", {}, [el("h3", { class: "alm-art-h3" }, "Mitigações e cuidados"), el("ul", { class: "md-list" }, art.mitigations.map((m) => el("li", {}, m)))]));
		if (Array.isArray(art.commands) && art.commands.length) nodes.push(el("div", {}, [el("h3", { class: "alm-art-h3" }, "Comandos de referência"), el("pre", { class: "md-code alm-art-code" }, art.commands.join("\n"))]));
		return nodes;
	}

	function buildOsNpcCard(os) {
		const isRef = os.catalogStatus === "referencia";
		const stat = (lbl, val) => el("div", { class: "os-npc-stat" }, [el("span", { class: "muted" }, lbl), el("strong", {}, val)]);
		const badges = el("div", { class: "alm-npc-badges" }, [el("span", { class: "badge" }, os.family), isRef ? el("span", { class: "pill pill-muted" }, "Fora do catálogo") : null].filter(Boolean));
		const kids = [
			el("div", { class: "gloss-head" }, [el("div", { class: "alm-npc-id" }, [renderOsIconSafe(os.id, 28), el("strong", {}, os.name)]), badges]),
			el("p", { class: "muted alm-art-text" }, `${os.origin}: ${os.philosophy}`),
			box("os-npc-grid", [stat("Kernel", os.kernel), stat("libc", os.libc), stat("Userland", os.userland), stat("Init", os.init), stat("Pacotes", os.pkg), stat("ISAs", os.isas)]),
			el("p", { class: "alm-art-text" }, [el("strong", {}, "Ponto forte: "), el("span", {}, os.strength)]),
			el("p", { class: "muted alm-art-text" }, [el("strong", {}, "Curiosidade: "), el("span", {}, os.curiosity)]),
		];
		if (isRef && os.whyExcluded) kids.push(el("p", { class: "muted alm-npc-note" }, [el("strong", {}, "Por que está fora do catálogo: "), el("span", {}, os.whyExcluded)]));
		return box("card alm-npc-card", kids);
	}

	function renderOsCardsTab() {
		const { OS_PROFILES = [], OS_FAMILIES = ["Todos"] } = window.PolyAlmanacOSData || {};
		const wrap = box("almanac-pane");
		const filterBar = el("div", { class: "pill-row alm-pill-row alm-os-filter-bar", role: "group", "aria-label": "Filtrar por família" });
		const grid = box("card-grid alm-npc-grid-wrap");
		let active = "Todos";
		const draw = () => {
			const list = OS_PROFILES.filter((p) => active === "Todos" || (active === "Fora do catálogo" ? p.catalogStatus === "referencia" : p.family === active));
			filterBar.querySelectorAll(".pill").forEach((b) => { const on = b.dataset.family === active; b.classList.toggle("active", on); b.setAttribute("aria-pressed", on ? "true" : "false"); });
			grid.replaceChildren(...(list.length ? list.map(buildOsNpcCard) : [el("p", { class: "muted" }, "Nenhum sistema encontrado.")]));
		};
		OS_FAMILIES.forEach((fam) => { const b = button(fam, () => { active = fam; draw(); }, `pill${fam === "Todos" ? " active" : ""}`); b.dataset.family = fam; filterBar.appendChild(b); });
		wrap.append(filterBar, grid); draw(); return wrap;
	}

	function renderGlossaryTab(highlightTerm) {
		const terms = termsList();
		const cats = ["Todas", ...Array.from(new Set(terms.map((t) => t.cat).filter(Boolean)))];
		const wrap = box("almanac-pane");
		const search = el("input", { type: "search", class: "search-input gloss-search", placeholder: "Filtrar termos (ex.: WHPX, SUID, IDOR, libc, Jail)...", "aria-label": "Filtrar termos do glossário", value: highlightTerm || "" });
		const catBar = el("div", { class: "pill-row alm-pill-row" });
		const list = el("div", { class: "alm-gloss-grid" });
		const findTerm = (window.PolyGlossary && window.PolyGlossary.findTerm) || (() => null);
		const resHi = highlightTerm ? findTerm(highlightTerm) : null;
		const hiKey = resHi ? resHi.key.toLowerCase() : String(highlightTerm || "").trim().toLowerCase();
		let activeCat = "Todas";
		const openArt = (t) => {
			const api = window.PolyGlossaryArticles;
			const art = api && typeof api.getArticle === "function" ? api.getArticle(t) : { title: t.label || t.key, category: t.cat, summary: t.short, deepDive: t.desc, mitigations: [] };
			openReaderModal(art.title, art.category, buildArticleNodes(art));
		};
		const draw = () => {
			const q = search.value.trim().toLowerCase();
			const resQ = q ? findTerm(q) : null;
			catBar.querySelectorAll(".pill").forEach((b) => b.classList.toggle("active", b.dataset.cat === activeCat));
			const matches = terms.filter((t) => (activeCat === "Todas" || t.cat === activeCat) && (!q || (resQ && t.key === resQ.key) || [t.key, t.label, t.cat, t.short, t.desc].some((v) => String(v || "").toLowerCase().includes(q))));
			if (!matches.length) { list.replaceChildren(el("p", { class: "muted" }, "Nenhum termo encontrado.")); return; }
			list.replaceChildren(...matches.map((t) => {
				const hi = Boolean(highlightTerm && ((resHi && t.key === resHi.key) || (t.key || "").toLowerCase() === hiKey || (t.label || "").toLowerCase() === hiKey));
				return el("div", { class: `card alm-gloss-card${hi ? " is-highlighted" : ""}` }, [
					el("div", { class: "alm-gloss-head" }, [el("strong", {}, t.label || t.key), el("span", { class: "badge" }, t.cat || "")]),
					el("p", { class: "muted alm-gloss-desc" }, t.desc),
					el("div", { class: "alm-gloss-foot" }, [button("Ler mais", () => openArt(t), "btn btn-sm btn-ghost")]),
				]);
			}));
		};
		cats.forEach((c) => { const b = button(c, () => { activeCat = c; draw(); }, `pill${c === "Todas" ? " active" : ""}`); b.dataset.cat = c; catBar.appendChild(b); });
		search.addEventListener("input", draw); wrap.append(box("gloss-toolbar", [search]), catBar, list); draw(); return wrap;
	}

	function renderSystemsTab() {
		const { CANONICAL_OS = [], SYSTEM_ARTICLES = {} } = alm();
		const slot = el("div", { class: "card alm-sys-card" });
		const tbody = el("tbody");
		const src = "flowchart LR\nWIN[Windows] --> LNX[Linux]\nLNX --> FBSD[FreeBSD]\nFBSD --> OBSD[OpenBSD]\nOBSD --> NBSD[NetBSD]\nNBSD --> ILL[illumos]";
		const diag = window.PolyMermaid && typeof window.PolyMermaid.render === "function" ? window.PolyMermaid.render(src) : el("p", { class: "muted" }, "Ordem canônica: Windows -> Linux -> FreeBSD -> OpenBSD -> NetBSD -> illumos.");
		const showSys = (id) => {
			const art = SYSTEM_ARTICLES[id]; if (!art) return;
			slot.replaceChildren(
				el("div", { class: "os-sys-head" }, [
					el("div", { class: "os-sys-title" }, [renderOsIconSafe(id, 24), el("h2", {}, art.title)]),
					button("Maximizar / Tela Cheia", () => openReaderModal(art.title, "Artigo de Sistema", buildArticleNodes(art)), "btn btn-sm btn-primary"),
				]),
				...buildArticleNodes(art),
			);
			tbody.querySelectorAll("tr").forEach((tr) => tr.classList.toggle("is-highlighted", tr.dataset.osId === id));
			if (diag.querySelectorAll) diag.querySelectorAll(".md-mermaid-node").forEach((g) => g.classList.toggle("is-active", g.dataset.osId === id));
		};
		CANONICAL_OS.forEach((r) => {
			const tr = el("tr", { "data-os-id": r.id, class: "alm-clickable" }, [
				el("td", {}, [el("div", { class: "os-inline" }, [renderOsIconSafe(r.id, 18), el("strong", {}, r.name)])]),
				el("td", {}, r.arch), el("td", {}, r.abi), el("td", {}, r.mitigations),
			]);
			tr.addEventListener("click", () => showSys(r.id)); tbody.appendChild(tr);
		});
		const table = el("table", { class: "matrix" }, [el("thead", {}, [el("tr", {}, ["Sistema", "Arquitetura", "Biblioteca / Syscalls", "Isolamento e Mitigações"].map((h) => el("th", {}, h)))]), tbody]);
		if (diag.querySelectorAll) {
			diag.querySelectorAll(".md-mermaid-node").forEach((g) => {
				const txt = (g.textContent || "").trim();
				const hit = CANONICAL_OS.find((o) => o.name.toLowerCase() === txt.toLowerCase() || o.id === MERMAID_MAP[txt.toUpperCase()]);
				if (!hit) return;
				g.dataset.osId = hit.id;
				g.setAttribute("role", "button"); g.setAttribute("tabindex", "0");
				g.addEventListener("click", () => showSys(hit.id));
				g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); showSys(hit.id); } });
			});
		}
		if (CANONICAL_OS[0]) showSys(CANONICAL_OS[0].id);
		return box("almanac-pane", [el("p", { class: "muted" }, "Clique em um nó do diagrama ou em uma linha da tabela para ler o artigo completo do sistema:"), diag, slot, el("div", { class: "table-wrap" }, [table])]);
	}

	function renderToolsTab() {
		const { TOOLS_REF = [] } = alm();
		const cards = TOOLS_REF.map(([title, items]) => box("card os-tool-card", [
			el("h3", {}, title),
			el("ul", { class: "os-tool-list" }, items.map(([osId, osLabel, cmd]) =>
				el("li", { class: "os-tool-item" }, [
					renderOsIconSafe(osId, 18),
					el("div", { class: "os-tool-text" }, [el("strong", {}, `${osLabel}: `), el("span", { class: "muted" }, cmd)]),
				]))),
		]));
		return box("almanac-pane os-tools-grid", cards);
	}

	function renderIndexTab(tracks, router) {
		const { DIFF_PT = DIFF_FB, DIFF_RANK = RANK_FB, FOCUS_PT = FOCUS_FB } = alm();
		const wrap = box("almanac-pane");
		const tbody = el("tbody");
		let sortKey = "name"; let sortAsc = true;
		const keyOf = (t, k) => k === "name" ? String(t.codename || t.id || "") : k === "mode" ? (t.mode === "challenge" ? "Desafio" : "Trilha") : k === "diff" ? (DIFF_RANK[t.difficulty] ?? 9) : (t.focus || []).map((f) => FOCUS_PT[f] || f).join(", ");
		const actBtn = (t) => {
			const has = Boolean(t.has_almanac);
			const btn = button("", () => router.navigate(has ? `#almanac/manual/${encodeURIComponent(t.id)}` : `#lobby/${encodeURIComponent(t.id)}`), `btn btn-sm btn-action alm-act-btn${has ? " btn-primary" : ""}`);
			btn.append(renderIcon(has ? "book" : "play", 14), el("span", {}, has ? "Estudar manual" : "Abrir operação"));
			return btn;
		};
		const draw = () => {
			const sorted = tracks.slice().sort((a, b) => { const va = keyOf(a, sortKey); const vb = keyOf(b, sortKey); const c = typeof va === "number" ? va - vb : String(va).localeCompare(String(vb), "pt-BR"); return sortAsc ? c : -c; });
			tbody.replaceChildren(...sorted.map((t) => el("tr", {}, [
				el("td", { class: "alm-cell" }, t.codename || t.id),
				el("td", { class: "alm-cell" }, t.mode === "challenge" ? "Desafio" : "Trilha"),
				el("td", { class: "alm-cell" }, DIFF_PT[t.difficulty] || "Médio"),
				el("td", { class: "alm-cell" }, (t.focus || []).map((f) => FOCUS_PT[f] || f).join(", ") || "Geral"),
				el("td", { class: "alm-cell alm-cell-center" }, [actBtn(t)]),
			])));
		};
		const heads = [["name", "Operação"], ["mode", "Modo"], ["diff", "Nível"], ["focus", "Foco"]].map(([k, lbl]) => {
			const ind = el("span", { class: "sort-indicator", "aria-hidden": "true" });
			const th = el("th", { class: "sortable alm-cell", tabindex: "0", role: "button" }, [el("span", {}, lbl), ind]);
			const toggle = () => { sortAsc = sortKey === k ? !sortAsc : true; sortKey = k; update(); draw(); };
			th.addEventListener("click", toggle);
			th.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } });
			return { key: k, th, ind };
		});
		const update = () => heads.forEach(({ key, th, ind }) => {
			const on = sortKey === key; th.setAttribute("aria-sort", on ? (sortAsc ? "ascending" : "descending") : "none"); ind.replaceChildren(renderIcon(on ? (sortAsc ? "chevronUp" : "chevronDown") : "chevronsUpDown", 13));
		});
		update(); draw();
		wrap.appendChild(el("div", { class: "table-wrap" }, [el("table", { class: "matrix" }, [el("thead", {}, [el("tr", {}, [...heads.map((h) => h.th), el("th", { class: "alm-cell alm-cell-center" }, "Ação")])]), tbody])]));
		return wrap;
	}
	window.PolyAlmanacTabs = { renderOsCardsTab, renderGlossaryTab, renderSystemsTab, renderToolsTab, renderIndexTab, closeAllModals };
})();
