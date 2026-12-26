(() => {
	"use strict";

	const SVG_NS = "http://www.w3.org/2000/svg";

	function svgEl(tag, attrs, text) {
		const node = document.createElementNS(SVG_NS, tag);
		if (attrs) {
			const keys = Object.keys(attrs);
			for (let i = 0; i < keys.length; i += 1) {
				node.setAttribute(keys[i], String(attrs[keys[i]]));
			}
		}
		if (text !== undefined) node.textContent = String(text);
		return node;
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
		const lines = String(source || "")
			.replace(/\r\n/g, "\n")
			.split("\n")
			.map((l) => l.trim())
			.filter((l) => l && !l.startsWith("%%"));
		if (!lines.length) return null;
		const head = /^(?:flowchart|graph)\s+(LR|RL|TD|TB)\b/i.exec(lines[0]);
		if (!head) return null;
		const dir = head[1].toUpperCase() === "TB" ? "TD" : head[1].toUpperCase();
		const nodes = new Map();
		const edges = [];

		function ensureNode(tok) {
			if (!tok) return null;
			const cur = nodes.get(tok.id);
			if (!cur) {
				nodes.set(tok.id, tok);
			} else if (cur.label === cur.id && tok.label !== tok.id) {
				cur.label = tok.label;
				cur.shape = tok.shape;
			}
			return tok.id;
		}

		const edgeRe = /^(.+?)\s*(==>|-\.->|-->)\s*(?:\|([^|]+)\|\s*)?(.+)$/;
		for (let i = 1; i < lines.length; i += 1) {
			const line = lines[i];
			const m = edgeRe.exec(line);
			if (m) {
				const from = ensureNode(parseNodeToken(m[1]));
				const to = ensureNode(parseNodeToken(m[4]));
				if (from && to) {
					edges.push({
						from,
						to,
						kind: m[2] === "==>" ? "thick" : m[2] === "-.->" ? "dashed" : "solid",
						label: m[3] ? m[3].trim() : "",
					});
				}
				continue;
			}
			const solo = parseNodeToken(line);
			if (solo) ensureNode(solo);
		}
		if (!nodes.size) return null;
		return { dir, nodes: Array.from(nodes.values()), edges };
	}

	function layoutGraph(graph) {
		const indeg = new Map();
		const adj = new Map();
		graph.nodes.forEach((n) => {
			indeg.set(n.id, 0);
			adj.set(n.id, []);
		});
		graph.edges.forEach((e) => {
			if (adj.has(e.from) && indeg.has(e.to)) {
				adj.get(e.from).push(e.to);
				indeg.set(e.to, indeg.get(e.to) + 1);
			}
		});
		const rank = new Map();
		const queue = [];
		indeg.forEach((d, id) => {
			if (d === 0) {
				rank.set(id, 0);
				queue.push(id);
			}
		});
		if (!queue.length && graph.nodes.length) {
			rank.set(graph.nodes[0].id, 0);
			queue.push(graph.nodes[0].id);
		}
		let head = 0;
		while (head < queue.length) {
			const u = queue[head++];
			const r = rank.get(u) || 0;
			(adj.get(u) || []).forEach((v) => {
				if (!rank.has(v) || rank.get(v) < r + 1) rank.set(v, r + 1);
				indeg.set(v, indeg.get(v) - 1);
				if (indeg.get(v) === 0) queue.push(v);
			});
		}
		graph.nodes.forEach((n) => {
			if (!rank.has(n.id)) rank.set(n.id, 0);
		});

		const cols = new Map();
		graph.nodes.forEach((n) => {
			const r = rank.get(n.id);
			if (!cols.has(r)) cols.set(r, []);
			cols.get(r).push(n);
		});

		const isHoriz = graph.dir === "LR" || graph.dir === "RL";
		const padX = 28, padY = 26, nodeW = 138, nodeH = 44;
		const gapMain = isHoriz ? 58 : 48, gapCross = isHoriz ? 28 : 34;
		const maxRank = Math.max(...Array.from(cols.keys()));
		let maxPerRank = 1;
		cols.forEach((list) => { if (list.length > maxPerRank) maxPerRank = list.length; });

		const totalW = isHoriz
			? padX * 2 + (maxRank + 1) * nodeW + maxRank * gapMain
			: padX * 2 + maxPerRank * nodeW + (maxPerRank - 1) * gapCross;
		const totalH = isHoriz
			? padY * 2 + maxPerRank * nodeH + (maxPerRank - 1) * gapCross
			: padY * 2 + (maxRank + 1) * nodeH + maxRank * gapMain;

		const pos = new Map();
		cols.forEach((list, r) => {
			const effR = graph.dir === "RL" ? maxRank - r : r;
			const span = list.length * (isHoriz ? nodeH : nodeW) + (list.length - 1) * gapCross;
			const startCross = ((isHoriz ? totalH : totalW) - span) / 2;
			list.forEach((n, idx) => {
				const cross = startCross + idx * ((isHoriz ? nodeH : nodeW) + gapCross);
				const main = (isHoriz ? padX : padY) + effR * ((isHoriz ? nodeW : nodeH) + gapMain);
				const x = isHoriz ? main : cross;
				const y = isHoriz ? cross : main;
				pos.set(n.id, { x, y, w: nodeW, h: nodeH, cx: x + nodeW / 2, cy: y + nodeH / 2 });
			});
		});

		return { pos, totalW, totalH, isHoriz };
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
		const { pos, totalW, totalH, isHoriz } = layoutGraph(graph);
		const wrap = document.createElement("div");
		wrap.className = "md-mermaid-wrap";
		const svg = svgEl("svg", {
			viewBox: `0 0 ${totalW} ${totalH}`,
			class: "md-mermaid-svg",
			role: "img",
			"aria-label": "Diagrama de fluxo",
		});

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
			const lineAttrs = {
				x1, y1, x2, y2,
				stroke: e.kind === "thick" ? "#a78bfa" : "#38bdf8",
				"stroke-width": e.kind === "thick" ? "2.6" : "1.8",
				"marker-end": `url(#${markerId})`,
			};
			if (e.kind === "dashed") lineAttrs["stroke-dasharray"] = "5 4";
			svg.appendChild(svgEl("line", lineAttrs));
			if (e.label) {
				const lx = (x1 + x2) / 2;
				const ly = (y1 + y2) / 2 - 5;
				svg.appendChild(svgEl("text", { x: lx, y: ly, fill: "#cbd5e1", "font-size": "10", "text-anchor": "middle" }, e.label));
			}
		});

		graph.nodes.forEach((n) => {
			const p = pos.get(n.id);
			const g = svgEl("g", { class: "md-mermaid-node" });
			if (n.shape === "diamond") {
				const pts = `${p.cx},${p.y - 4} ${p.x + p.w + 4},${p.cy} ${p.cx},${p.y + p.h + 4} ${p.x - 4},${p.cy}`;
				g.appendChild(svgEl("polygon", { points: pts, fill: "#162036", stroke: "#a78bfa", "stroke-width": "1.6" }));
			} else {
				g.appendChild(svgEl("rect", {
					x: p.x, y: p.y, width: p.w, height: p.h,
					rx: n.shape === "round" ? "20" : "6",
					fill: "#0f1626", stroke: "#38bdf8", "stroke-width": "1.5",
				}));
			}
			const lbl = n.label.length > 22 ? `${n.label.slice(0, 21)}…` : n.label;
			g.appendChild(svgEl("text", { x: p.cx, y: p.cy + 4, fill: "#e6edf7", "font-size": "11", "font-family": "ui-monospace, monospace", "text-anchor": "middle" }, lbl));
			svg.appendChild(g);
		});

		wrap.appendChild(svg);
		return wrap;
	}

	window.PolyMermaid = { render, parseFlowchart };
})();
