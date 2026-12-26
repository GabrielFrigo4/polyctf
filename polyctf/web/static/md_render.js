(() => {
	"use strict";

	const { el, box, button, bindRovingKeys, isSafeLoopbackUrl } = window.PolyAPI;

	function appendInline(parent, text, onTermClick) {
		const re = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[\[[^\]]+\]\]|\[[^\]]+\]\([^)]+\))/g;
		let last = 0;
		let m;
		while ((m = re.exec(text)) !== null) {
			if (m.index > last)
				parent.appendChild(document.createTextNode(text.slice(last, m.index)));
			const tok = m[0];
			if (tok.startsWith("`")) {
				parent.appendChild(el("code", { class: "md-inline-code" }, tok.slice(1, -1)));
			} else if (tok.startsWith("**")) {
				parent.appendChild(el("strong", {}, tok.slice(2, -2)));
			} else if (tok.startsWith("*")) {
				parent.appendChild(el("em", {}, tok.slice(1, -1)));
			} else if (tok.startsWith("[[")) {
				const inner = tok.slice(2, -2);
				const parts = inner.split("|");
				const key = parts[0].trim();
				const label = (parts[1] || parts[0]).trim();
				const btn = el(
					"button",
					{ type: "button", class: "gloss-term", title: `Ver "${key}" no Glossário` },
					label,
				);
				btn.addEventListener("click", () => {
					if (onTermClick) onTermClick(key);
					else if (window.PolyRouter)
						window.PolyRouter.navigate(`#almanac/${encodeURIComponent(key)}`);
				});
				parent.appendChild(btn);
			} else if (tok.startsWith("[")) {
				const sep = tok.indexOf("](");
				const label = tok.slice(1, sep);
				const href = tok.slice(sep + 2, -1).trim();
				if (href.startsWith("#") || (isSafeLoopbackUrl && isSafeLoopbackUrl(href))) {
					parent.appendChild(el("a", { class: "md-link", href }, label));
				} else {
					parent.appendChild(document.createTextNode(label));
				}
			}
			last = re.lastIndex;
		}
		if (last < text.length) parent.appendChild(document.createTextNode(text.slice(last)));
	}

	function parseCells(line) {
		return line
			.trim()
			.replace(/^\|/, "")
			.replace(/\|$/, "")
			.split("|")
			.map((c) => c.trim());
	}

	function isTableSep(line) {
		return /^\|?(\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?$/.test(line.trim());
	}

	function render(container, markdown, opts) {
		const options = opts || {};
		const onTermClick = options.onTermClick || null;
		container.replaceChildren();
		const text = String(markdown || "").replace(/\r\n/g, "\n");
		if (!text.trim()) {
			container.appendChild(
				el("p", { class: "muted" }, options.emptyText || "Sem conteúdo."),
			);
			return;
		}
		const lines = text.split("\n");
		let i = 0;
		while (i < lines.length) {
			const line = lines[i];
			const trimmed = line.trim();
			if (!trimmed) {
				i += 1;
				continue;
			}
			if (trimmed.startsWith("```")) {
				const lang = trimmed.slice(3).trim();
				const buf = [];
				i += 1;
				while (i < lines.length && !lines[i].trim().startsWith("```")) {
					buf.push(lines[i]);
					i += 1;
				}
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
			if (/^(-{3,}|\*{3,})$/.test(trimmed)) {
				container.appendChild(el("hr", { class: "md-hr" }));
				i += 1;
				continue;
			}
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
					appendInline(p, lines[i].trim().replace(/^>\s?/, ""), onTermClick);
					bq.appendChild(p);
					i += 1;
				}
				container.appendChild(bq);
				continue;
			}
			if (trimmed.includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
				const headers = parseCells(lines[i]);
				i += 2;
				const table = el("table", { class: "matrix md-table" });
				const thead = el("thead");
				const htr = el("tr");
				headers.forEach((h) => {
					const th = el("th");
					appendInline(th, h, onTermClick);
					htr.appendChild(th);
				});
				thead.appendChild(htr);
				table.appendChild(thead);
				const tbody = el("tbody");
				while (i < lines.length && lines[i].trim().includes("|") && lines[i].trim()) {
					const tr = el("tr");
					parseCells(lines[i]).forEach((cell) => {
						const td = el("td");
						appendInline(td, cell, onTermClick);
						tr.appendChild(td);
					});
					tbody.appendChild(tr);
					i += 1;
				}
				table.appendChild(tbody);
				container.appendChild(el("div", { class: "table-wrap" }, [table]));
				continue;
			}
			if (/^[-*]\s+/.test(trimmed)) {
				const ul = el("ul", { class: "md-list" });
				while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
					const li = el("li");
					appendInline(li, lines[i].trim().replace(/^[-*]\s+/, ""), onTermClick);
					ul.appendChild(li);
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
				i < lines.length &&
				lines[i].trim() &&
				!lines[i].trim().startsWith("```") &&
				!lines[i].trim().startsWith("#") &&
				!lines[i].trim().startsWith(">") &&
				!/^[-*]\s+/.test(lines[i].trim()) &&
				!/^\d+\.\s+/.test(lines[i].trim())
			) {
				if (
					lines[i].trim().includes("|") &&
					i + 1 < lines.length &&
					isTableSep(lines[i + 1])
				)
					break;
				para.push(lines[i].trim());
				i += 1;
			}
			const p = el("p", { class: "md-p" });
			appendInline(p, para.join(" "), onTermClick);
			container.appendChild(p);
		}
	}

	function createDocView(markdownText, opts) {
		const options = opts || {};
		let mode = options.initialMode === "raw" ? "raw" : "formatted";
		const wrap = box(`md-doc-wrap ${options.className || ""}`.trim());
		const body = box("md-body");
		const fmtBtn = button("Formatado", () => setMode("formatted"), "md-mode-btn");
		const rawBtn = button("Markdown bruto", () => setMode("raw"), "md-mode-btn");
		const toolbar = el(
			"div",
			{ class: "md-toolbar", role: "group", "aria-label": "Modo de visualização" },
			[fmtBtn, rawBtn],
		);
		if (bindRovingKeys) bindRovingKeys(toolbar, ".md-mode-btn", "horizontal");

		function setMode(next) {
			mode = next;
			fmtBtn.setAttribute("aria-pressed", mode === "formatted" ? "true" : "false");
			rawBtn.setAttribute("aria-pressed", mode === "raw" ? "true" : "false");
			fmtBtn.classList.toggle("active", mode === "formatted");
			rawBtn.classList.toggle("active", mode === "raw");
			if (mode === "formatted") {
				render(body, markdownText, options);
			} else {
				body.replaceChildren(
					el("pre", { class: "doc md-raw" }, markdownText || options.emptyText || ""),
				);
			}
		}

		wrap.append(toolbar, body);
		setMode(mode);
		return wrap;
	}

	window.PolyMD = { render, createDocView };
})();
