(() => {
	"use strict";

	const { el, box, button, bindRovingKeys, isSafeLoopbackUrl } = window.PolyAPI;

	function appendInline(parent, text, onTermClick) {
		const re = /(`[^`]+`|\*\*(?:(?!\*\*).)+\*\*|\*[^*]+\*|\[\[[^\]]+\]\]|\[[^\]]+\]\([^)]+\))/g;
		let last = 0, m;
		while ((m = re.exec(text)) !== null) {
			if (m.index > last) parent.appendChild(document.createTextNode(text.slice(last, m.index)));
			const tok = m[0];
			if (tok.startsWith("`")) {
				parent.appendChild(el("code", { class: "md-inline-code" }, tok.slice(1, -1)));
			} else if (tok.startsWith("**")) {
				const strong = el("strong");
				appendInline(strong, tok.slice(2, -2), onTermClick);
				parent.appendChild(strong);
			} else if (tok.startsWith("*")) {
				const em = el("em");
				appendInline(em, tok.slice(1, -1), onTermClick);
				parent.appendChild(em);
			} else if (tok.startsWith("[[")) {
				const parts = tok.slice(2, -2).split("|");
				const key = parts[0].trim();
				const btn = el("button", { type: "button", class: "gloss-term", title: `Ver "${key}" no Glossário` }, (parts[1] || parts[0]).trim());
				btn.addEventListener("click", () => {
					if (onTermClick) onTermClick(key);
					else if (window.PolyRouter) window.PolyRouter.navigate(`#almanac/${encodeURIComponent(key)}`);
				});
				parent.appendChild(btn);
			} else if (tok.startsWith("[")) {
				const sep = tok.indexOf("](");
				const label = tok.slice(1, sep);
				const href = tok.slice(sep + 2, -1).trim();
				parent.appendChild(href.startsWith("#") || (isSafeLoopbackUrl && isSafeLoopbackUrl(href))
					? el("a", { class: "md-link", href }, label) : document.createTextNode(label));
			}
			last = re.lastIndex;
		}
		if (last < text.length) parent.appendChild(document.createTextNode(text.slice(last)));
	}

	const parseCells = (line) => line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
	const isTableSep = (line) => /^\|?(\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?$/.test(line.trim());

	function render(container, markdown, opts) {
		const options = opts || {};
		const onTermClick = options.onTermClick || null;
		container.replaceChildren();
		const text = String(markdown || "").replace(/\r\n/g, "\n");
		if (!text.trim()) {
			container.appendChild(el("p", { class: "muted" }, options.emptyText || "Sem conteúdo."));
			return;
		}
		const lines = text.split("\n");
		let i = 0;
		while (i < lines.length) {
			const trimmed = lines[i].trim();
			if (!trimmed) { i += 1; continue; }
			if (trimmed.startsWith("```")) {
				const lang = trimmed.slice(3).trim();
				const buf = [];
				i += 1;
				while (i < lines.length && !lines[i].trim().startsWith("```")) buf.push(lines[i++]);
				if (i < lines.length) i += 1;
				const rawCode = buf.join("\n");
				if (lang.toLowerCase() === "mermaid" && window.PolyMermaid) {
					container.appendChild(window.PolyMermaid.render(rawCode));
				} else {
					const codeEl = el("code", lang ? { "data-lang": lang } : {});
					if (window.PolyHL) codeEl.appendChild(window.PolyHL.highlight(rawCode, lang));
					else codeEl.textContent = rawCode;
					container.appendChild(el("pre", { class: "md-code" }, [codeEl]));
				}
				continue;
			}
			if (/^(-{3,}|\*{3,})$/.test(trimmed)) { container.appendChild(el("hr", { class: "md-hr" })); i += 1; continue; }
			const hm = /^(#{1,3})\s+(.*)$/.exec(trimmed);
			if (hm) {
				const tag = hm[1].length === 1 ? "h2" : hm[1].length === 2 ? "h3" : "h4";
				const h = el(tag, { class: `md-${tag}` });
				appendInline(h, hm[2].trim(), onTermClick);
				container.appendChild(h);
				i += 1;
				continue;
			}
			if (trimmed.startsWith(">")) {
				const bq = el("blockquote", { class: "md-quote" });
				while (i < lines.length && lines[i].trim().startsWith(">")) {
					const p = el("p");
					appendInline(p, lines[i++].trim().replace(/^>\s?/, ""), onTermClick);
					bq.appendChild(p);
				}
				container.appendChild(bq);
				continue;
			}
			if (trimmed.includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
				const headers = parseCells(lines[i]);
				i += 2;
				const table = el("table", { class: "matrix md-table" });
				const htr = el("tr");
				headers.forEach((h) => { const th = el("th"); appendInline(th, h, onTermClick); htr.appendChild(th); });
				table.appendChild(el("thead", null, [htr]));
				const tbody = el("tbody");
				while (i < lines.length && lines[i].trim().includes("|") && lines[i].trim()) {
					const tr = el("tr");
					parseCells(lines[i++]).forEach((cell) => { const td = el("td"); appendInline(td, cell, onTermClick); tr.appendChild(td); });
					tbody.appendChild(tr);
				}
				table.appendChild(tbody);
				container.appendChild(el("div", { class: "table-wrap" }, [table]));
				continue;
			}
			if (/^[-*]\s+/.test(trimmed)) {
				const ul = el("ul", { class: "md-list" });
				while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
					const itemText = lines[i].trim().replace(/^[-*]\s+/, "");
					const tm = /^\[([ xX])\]\s+(.*)$/.exec(itemText);
					if (tm) {
						ul.classList.add("md-task-list");
						const cb = el("input", { type: "checkbox", class: "md-task-box" });
						if (tm[1].toLowerCase() === "x") cb.checked = true;
						const span = el("span");
						appendInline(span, tm[2], onTermClick);
						ul.appendChild(el("li", { class: "md-task-item" }, [el("label", { class: "md-task-label" }, [cb, span])]));
					} else {
						const li = el("li");
						appendInline(li, itemText, onTermClick);
						ul.appendChild(li);
					}
					i += 1;
				}
				container.appendChild(ul);
				continue;
			}
			if (/^\d+\.\s+/.test(trimmed)) {
				const ol = el("ol", { class: "md-list" });
				while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
					const li = el("li");
					appendInline(li, lines[i].trim().replace(/^\d+\.\s+/, ""), onTermClick);
					ol.appendChild(li);
					i += 1;
				}
				container.appendChild(ol);
				continue;
			}
			const para = [];
			while (
				i < lines.length && lines[i].trim() &&
				!lines[i].trim().startsWith("```") && !lines[i].trim().startsWith("#") &&
				!lines[i].trim().startsWith(">") && !/^[-*]\s+/.test(lines[i].trim()) && !/^\d+\.\s+/.test(lines[i].trim())
			) {
				if (lines[i].trim().includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) break;
				para.push(lines[i].trim());
				i += 1;
			}
			const p = el("p", { class: "md-p" });
			appendInline(p, para.join(" "), onTermClick);
			container.appendChild(p);
		}
	}

	function openDocModal(markdownText, mode, options) {
		const title = options.title || "Dossiê";
		const bg = el("div", { class: "poly-modal-backdrop", "data-modal": "true", role: "dialog", "aria-modal": "true", "aria-label": title });
		const dlg = el("div", { class: "poly-modal-dialog is-wide" });
		const body = box("poly-modal-body");
		if (mode === "formatted") {
			const mdBody = box("md-body");
			render(mdBody, markdownText, options);
			body.appendChild(mdBody);
		} else {
			body.appendChild(el("pre", { class: "doc md-raw" }, markdownText || options.emptyText || ""));
		}
		const close = () => {
			document.removeEventListener("keydown", onKey);
			window.removeEventListener("poly:route", close);
			window.removeEventListener("hashchange", close);
			bg.remove();
		};
		const onKey = (e) => { if (e.key === "Escape") close(); };
		bg.addEventListener("click", (e) => { if (e.target === bg) close(); });
		document.addEventListener("keydown", onKey);
		window.addEventListener("poly:route", close);
		window.addEventListener("hashchange", close);
		dlg.append(el("div", { class: "poly-modal-head" }, [el("strong", { class: "poly-modal-title" }, title), button("Fechar (Esc)", close, "btn btn-sm btn-primary")]), body);
		bg.appendChild(dlg);
		document.body.appendChild(bg);
	}

	function createDocView(markdownText, opts) {
		const options = opts || {};
		let mode = options.initialMode === "raw" ? "raw" : "formatted";
		const wrap = box(`md-doc-wrap ${options.className || ""}`.trim());
		const body = box("md-body");
		const fmtBtn = button("Formatado", () => setMode("formatted"), "md-mode-btn");
		const rawBtn = button("Markdown bruto", () => setMode("raw"), "md-mode-btn");
		const maxBtn = button("Maximizar", () => openDocModal(markdownText, mode, options), "btn btn-sm md-max-btn");
		const toolbar = el("div", { class: "md-toolbar", role: "group", "aria-label": "Modo de visualização" }, [fmtBtn, rawBtn, maxBtn]);
		if (bindRovingKeys) bindRovingKeys(toolbar, ".md-mode-btn", "horizontal");
		function setMode(next) {
			mode = next;
			fmtBtn.setAttribute("aria-pressed", mode === "formatted" ? "true" : "false");
			rawBtn.setAttribute("aria-pressed", mode === "raw" ? "true" : "false");
			fmtBtn.classList.toggle("active", mode === "formatted");
			rawBtn.classList.toggle("active", mode === "raw");
			if (mode === "formatted") render(body, markdownText, options);
			else body.replaceChildren(el("pre", { class: "doc md-raw" }, markdownText || options.emptyText || ""));
		}
		if (options.toolbarSlot && typeof options.toolbarSlot.replaceChildren === "function") {
			options.toolbarSlot.replaceChildren(toolbar);
			wrap.append(body);
		} else {
			wrap.append(toolbar, body);
		}
		setMode(mode);
		return wrap;
	}

	window.PolyMD = { render, createDocView };
})();
