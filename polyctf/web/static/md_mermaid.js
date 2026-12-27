(() => {
	"use strict";

	const SVG_NS = "http://www.w3.org/2000/svg";
	const FONT_SIZE = 12, CHAR_PX = 8.4, LINE_H = 16, MAX_CHARS = 24, PAD = 24;

	function svgEl(tag, attrs, text) {
		const node = document.createElementNS(SVG_NS, tag);
		if (attrs) Object.keys(attrs).forEach((k) => node.setAttribute(k, String(attrs[k])));
		if (text !== undefined) node.textContent = String(text);
		return node;
	}

	const estimatePx = (text, charPx = CHAR_PX) => String(text || "").length * charPx;

	function wrapLabel(label, maxChars = MAX_CHARS) {
		const raw = String(label || "").replace(/<br\s*\/?>/gi, "\n").trim();
		if (!raw) return [""];
		const out = [];
		raw.split("\n").forEach((para) => {
			const words = para.trim().split(/\s+/).filter(Boolean);
			if (!words.length) return;
			let cur = words[0];
			for (let i = 1; i < words.length; i += 1) {
				const cand = `${cur} ${words[i]}`;
				if (cand.length <= maxChars) cur = cand;
				else { out.push(cur); cur = words[i]; }
			}
			out.push(cur);
		});
		return out.length ? out : [""];
	}

	function measureNode(tok) {
		const isDiam = tok.shape === "diamond";
		const lines = wrapLabel(tok.label, isDiam ? 20 : MAX_CHARS);
		const maxLinePx = lines.reduce((m, ln) => Math.max(m, estimatePx(ln, CHAR_PX)), 0);
		const wt = maxLinePx + 24;
		const ht = lines.length * LINE_H + 16;
		const w = isDiam
			? Math.max(180, Math.ceil(1.85 * wt + 36))
			: Math.max(148, Math.ceil(maxLinePx + 36));
		const h = isDiam
			? Math.max(96, Math.ceil(2.15 * ht + 24))
			: lines.length * LINE_H + 26;
		return { ...tok, lines, maxLinePx, wt, ht, w, h };
	}

	function parseNodeToken(raw) {
		const s = raw.trim();
		const mDiam = /^([A-Za-z0-9_.-]+)\s*\{([^}]+)\}$/.exec(s);
		if (mDiam) return { id: mDiam[1], label: mDiam[2].trim(), shape: "diamond" };
		const mRound = /^([A-Za-z0-9_.-]+)\s*\(([^)]+)\)$/.exec(s);
		if (mRound) return { id: mRound[1], label: mRound[2].trim(), shape: "round" };
		const mRect = /^([A-Za-z0-9_.-]+)\s*\[([^\]]+)\]$/.exec(s);
		if (mRect) return { id: mRect[1], label: mRect[2].trim(), shape: "rect" };
		return /^[A-Za-z0-9_.-]+$/.test(s) ? { id: s, label: s, shape: "rect" } : null;
	}

	function parseFlowchart(source) {
		const lines = String(source || "").replace(/\r\n/g, "\n").split("\n").map((l) => l.trim()).filter((l) => l && !l.startsWith("%%"));
		if (!lines.length) return null;
		const head = /^(?:flowchart|graph)\s+(LR|RL|TD|TB)\b/i.exec(lines[0]);
		if (!head) return null;
		const dir = head[1].toUpperCase() === "TB" ? "TD" : head[1].toUpperCase();
		const nodes = new Map();
		const edges = [];

		function ensureNode(tok) {
			if (!tok) return null;
			const cur = nodes.get(tok.id);
			if (!cur) nodes.set(tok.id, tok);
			else if (cur.label === cur.id && tok.label !== tok.id) {
				cur.label = tok.label;
				cur.shape = tok.shape;
			}
			return tok.id;
		}

		const skipRe = /^(?:subgraph\b|end$|classDef\b|class\b|style\b|linkStyle\b|direction\b)/i;
		const edgeRe = /^(.+?)\s*(==>|-\.->|-->)\s*(?:\|([^|]+)\|\s*)?(.+)$/;
		for (let i = 1; i < lines.length; i += 1) {
			const line = lines[i];
			if (skipRe.test(line)) continue;
			const m = edgeRe.exec(line);
			if (m) {
				const from = ensureNode(parseNodeToken(m[1]));
				const to = ensureNode(parseNodeToken(m[4]));
				if (from && to) {
					edges.push({
						from, to,
						kind: m[2] === "==>" ? "thick" : m[2] === "-.->" ? "dashed" : "solid",
						label: m[3] ? m[3].trim() : "",
					});
				}
				continue;
			}
			const solo = parseNodeToken(line);
			if (solo) ensureNode(solo);
		}
		return nodes.size ? { dir, nodes: Array.from(nodes.values()), edges } : null;
	}

	function layoutGraph(graph) {
		const sized = graph.nodes.map(measureNode);
		const indeg = new Map(sized.map((n) => [n.id, 0]));
		const adj = new Map(sized.map((n) => [n.id, []]));
		graph.edges.forEach((e) => {
			if (adj.has(e.from) && indeg.has(e.to)) {
				adj.get(e.from).push(e.to);
				indeg.set(e.to, indeg.get(e.to) + 1);
			}
		});
		const rank = new Map();
		const queue = [];
		indeg.forEach((d, id) => { if (d === 0) { rank.set(id, 0); queue.push(id); } });
		if (!queue.length && sized.length) { rank.set(sized[0].id, 0); queue.push(sized[0].id); }
		for (let h = 0; h < queue.length; h += 1) {
			const u = queue[h];
			const r = rank.get(u) || 0;
			(adj.get(u) || []).forEach((v) => {
				if (!rank.has(v) || rank.get(v) < r + 1) rank.set(v, r + 1);
				indeg.set(v, indeg.get(v) - 1);
				if (indeg.get(v) === 0) queue.push(v);
			});
		}
		const cols = new Map();
		sized.forEach((n) => {
			const r = rank.has(n.id) ? rank.get(n.id) : 0;
			if (!cols.has(r)) cols.set(r, []);
			cols.get(r).push(n);
		});

		const isHoriz = graph.dir === "LR" || graph.dir === "RL";
		const maxEdgeLblW = graph.edges.reduce((m, e) => Math.max(m, e.label ? estimatePx(e.label, 6.8) + 18 : 0), 0);
		const gapMain = isHoriz ? Math.max(60, Math.ceil(maxEdgeLblW + 20)) : Math.max(52, maxEdgeLblW ? 60 : 52);
		const gapCross = isHoriz ? 28 : 30;
		const maxRank = Math.max(...Array.from(cols.keys()));

		const rankMain = [];
		let maxCrossSpan = 0;
		for (let r = 0; r <= maxRank; r += 1) {
			const list = cols.get(graph.dir === "RL" ? maxRank - r : r) || [];
			const mainSize = list.reduce((m, n) => Math.max(m, isHoriz ? n.w : n.h), 0);
			const crossSpan = list.reduce((s, n) => s + (isHoriz ? n.h : n.w), 0) + Math.max(0, list.length - 1) * gapCross;
			rankMain.push({ list, mainSize, crossSpan });
			if (crossSpan > maxCrossSpan) maxCrossSpan = crossSpan;
		}

		const mainTotal = rankMain.reduce((s, col) => s + col.mainSize, 0) + Math.max(0, rankMain.length - 1) * gapMain;
		const totalW = PAD * 2 + (isHoriz ? mainTotal : maxCrossSpan);
		const totalH = PAD * 2 + (isHoriz ? maxCrossSpan : mainTotal);

		const pos = new Map();
		let cursorMain = PAD;
		rankMain.forEach((col) => {
			let cursorCross = ((isHoriz ? totalH : totalW) - col.crossSpan) / 2;
			col.list.forEach((n) => {
				const mainOffset = (col.mainSize - (isHoriz ? n.w : n.h)) / 2;
				const x = isHoriz ? cursorMain + mainOffset : cursorCross;
				const y = isHoriz ? cursorCross : cursorMain + mainOffset;
				pos.set(n.id, { x, y, w: n.w, h: n.h, cx: x + n.w / 2, cy: y + n.h / 2 });
				cursorCross += (isHoriz ? n.h : n.w) + gapCross;
			});
			cursorMain += col.mainSize + gapMain;
		});

		return { sized, pos, totalW, totalH, isHoriz };
	}

	function render(source) {
		const graph = parseFlowchart(source);
		if (!graph) {
			const pre = document.createElement("pre");
			pre.className = "md-code md-mermaid-fallback";
			const code = document.createElement("code");
			code.setAttribute("data-lang", "mermaid");
			code.textContent = String(source || "");
			pre.appendChild(code);
			return pre;
		}
		const { sized, pos, totalW, totalH, isHoriz } = layoutGraph(graph);
		const wrap = document.createElement("div");
		wrap.className = "md-mermaid-wrap";
		const svg = svgEl("svg", { viewBox: `0 0 ${totalW} ${totalH}`, class: "md-mermaid-svg", role: "img", "aria-label": "Diagrama de fluxo" });
		const markerId = `mm-arrow-${Math.random().toString(36).slice(2, 8)}`;
		const defs = svgEl("defs");
		const marker = svgEl("marker", { id: markerId, viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "6", markerHeight: "6", orient: "auto-start-reverse" });
		marker.appendChild(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#38bdf8" }));
		defs.appendChild(marker);
		svg.appendChild(defs);

		graph.edges.forEach((e) => {
			const a = pos.get(e.from);
			const b = pos.get(e.to);
			if (!a || !b) return;
			const x1 = isHoriz ? (a.cx <= b.cx ? a.x + a.w : a.x) : a.cx;
			const y1 = isHoriz ? a.cy : a.cy <= b.cy ? a.y + a.h : a.y;
			const x2 = isHoriz ? (a.cx <= b.cx ? b.x : b.x + b.w) : b.cx;
			const y2 = isHoriz ? b.cy : a.cy <= b.cy ? b.y : b.y + b.h;
			const attrs = { x1, y1, x2, y2, stroke: e.kind === "thick" ? "#a78bfa" : "#38bdf8", "stroke-width": e.kind === "thick" ? "2.6" : "1.8", "marker-end": `url(#${markerId})` };
			if (e.kind === "dashed") attrs["stroke-dasharray"] = "5 4";
			svg.appendChild(svgEl("line", attrs));
			if (e.label) {
				const lx = (x1 + x2) / 2, ly = (y1 + y2) / 2;
				const lw = Math.ceil(estimatePx(e.label, 6.8) + 14);
				svg.appendChild(svgEl("rect", { x: lx - lw / 2, y: ly - 9, width: lw, height: 18, rx: 4, fill: "#0b1120", stroke: "#1e293b", "stroke-width": "1" }));
				svg.appendChild(svgEl("text", { x: lx, y: ly + 3.5, fill: "#cbd5e1", "font-size": "10.5", "font-family": "ui-monospace, monospace", "text-anchor": "middle" }, e.label));
			}
		});

		sized.forEach((n) => {
			const p = pos.get(n.id);
			const g = svgEl("g", { class: "md-mermaid-node", "data-node-id": n.id, "data-node-label": n.label });
			if (n.shape === "diamond") {
				const pts = `${p.cx},${p.y} ${p.x + p.w},${p.cy} ${p.cx},${p.y + p.h} ${p.x},${p.cy}`;
				g.appendChild(svgEl("polygon", { points: pts, fill: "#162036", stroke: "#a78bfa", "stroke-width": "1.6" }));
			} else {
				g.appendChild(svgEl("rect", { x: p.x, y: p.y, width: p.w, height: p.h, rx: n.shape === "round" ? "20" : "6", fill: "#0f1626", stroke: "#38bdf8", "stroke-width": "1.5" }));
			}
			const txt = svgEl("text", { x: p.cx, fill: "#e6edf7", "font-size": String(FONT_SIZE), "font-family": "ui-monospace, monospace", "text-anchor": "middle" });
			const startY = p.cy - ((n.lines.length - 1) * LINE_H) / 2 + 4;
			n.lines.forEach((ln, idx) => txt.appendChild(svgEl("tspan", { x: p.cx, y: startY + idx * LINE_H }, ln)));
			g.appendChild(txt);
			svg.appendChild(g);
		});

		wrap.appendChild(svg);
		return wrap;
	}

	window.PolyMermaid = { render, parseFlowchart, measureNode, layoutGraph, wrapLabel };
})();
