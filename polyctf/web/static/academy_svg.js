(() => {
	"use strict";

	const NS = "http://www.w3.org/2000/svg";

	function s(tag, attrs, text) {
		const node = document.createElementNS(NS, tag);
		Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, String(v)));
		if (text !== undefined) node.textContent = text;
		return node;
	}

	function defs(markerId) {
		const d = s("defs");
		const mk = s("marker", {
			id: markerId,
			viewBox: "0 0 10 10",
			refX: 9,
			refY: 5,
			markerWidth: 7,
			markerHeight: 7,
			orient: "auto-start-reverse",
		});
		mk.appendChild(s("path", { d: "M0 0 L10 5 L0 10 z", class: "ac-arrow" }));
		d.appendChild(mk);
		return d;
	}

	function anchors(a, b) {
		if (Math.abs(a.y - b.y) < Math.min(a.h, b.h)) {
			const right = a.x < b.x;
			return [
				right ? a.x + a.w : a.x,
				a.y + a.h / 2,
				right ? b.x : b.x + b.w,
				b.y + b.h / 2,
			];
		}
		const down = a.y < b.y;
		return [a.x + a.w / 2, down ? a.y + a.h : a.y, b.x + b.w / 2, down ? b.y : b.y + b.h];
	}

	function nodeEl(n, activate) {
		const g = s("g", {
			class: `ac-node ${n.cls}`.trim(),
			tabindex: 0,
			role: "button",
			"data-node": n.id,
			"aria-label": `${n.label}: ${n.sub}`,
		});
		g.appendChild(s("rect", { x: n.x, y: n.y, width: n.w, height: n.h, rx: 8 }));
		const two = Boolean(n.sub);
		function fitText(text, x, y, cls, baseSize, charPx, maxW) {
			const est = String(text || "").length * charPx;
			let finalCls = cls;
			const attrs = { x, y, "text-anchor": "middle" };
			if (est > maxW && maxW > 0) {
				const ratio = maxW / est;
				if (ratio < 0.78) finalCls = `${cls} ac-fs-xs`;
				else finalCls = `${cls} ac-fs-sm`;
				attrs.textLength = Math.floor(maxW);
				attrs.lengthAdjust = "spacingAndGlyphs";
			}
			attrs.class = finalCls;
			return s("text", attrs, text);
		}
		const maxW = Math.max(24, (n.w || 120) - 16);
		g.appendChild(
			fitText(n.label, n.x + n.w / 2, n.y + n.h / 2 + (two ? -3 : 4), "ac-label", 12, 7.2, maxW),
		);
		if (two)
			g.appendChild(
				fitText(n.sub, n.x + n.w / 2, n.y + n.h / 2 + 12, "ac-sub", 10.5, 6.0, maxW),
			);
		g.addEventListener("click", () => activate(n));
		g.addEventListener("keydown", (ev) => {
			if (ev.key !== "Enter" && ev.key !== " " && ev.key !== "Spacebar") return;
			ev.preventDefault();
			activate(n);
		});
		return g;
	}

	function build(moduleId, onSelect, opts) {
		const mod = window.PolyAcademyData.modules.find(
			(m) => m.id === moduleId || m.svgId === moduleId,
		);
		if (!mod) return null;
		let variant = null;
		if (Array.isArray(mod.variants)) {
			const vid = opts && opts.variant;
			variant =
				(vid && mod.variants.find((v) => v.id === vid)) || mod.variants[0] || null;
		} else if (mod.variants) {
			variant =
				mod.variants[
					(opts && opts.variant) || (mod.variantOrder && mod.variantOrder[0])
				] || null;
		}
		const nodes = (mod.nodes || []).concat(mod.fixed || [], variant ? variant.nodes : []);
		const edges = (mod.edges || []).concat(variant ? variant.edges : []);
		const byId = new Map(nodes.map((n) => [n.id, n]));
		const markerId = `ac-arrow-${mod.id}${variant ? `-${variant.id}` : ""}`;
		const svg = s("svg", {
			id: mod.svgId,
			viewBox: (variant && variant.viewBox) || mod.viewBox || "0 0 880 380",
			preserveAspectRatio: "xMidYMid meet",
			class: "ac-svg",
			role: "group",
			"aria-label": `Diagrama: ${mod.title}`,
		});
		svg.appendChild(defs(markerId));
		(mod.bands || []).forEach(([x, y, w, h, label]) => {
			svg.appendChild(s("rect", { x, y, width: w, height: h, rx: 10, class: "ac-band" }));
			svg.appendChild(s("text", { x: x + 12, y: y + 18, class: "ac-band-label" }, label));
		});
		((variant && variant.rowLabels) || mod.rowLabels || []).forEach(([x, y, label]) => {
			svg.appendChild(s("text", { x, y, class: "ac-row-label" }, label));
		});
		edges.forEach(([from, to, dashed]) => {
			const a = byId.get(from);
			const b = byId.get(to);
			if (!a || !b) return;
			const [x1, y1, x2, y2] = anchors(a, b);
			svg.appendChild(
				s("line", {
					x1,
					y1,
					x2,
					y2,
					class: dashed ? "ac-edge ac-dashed" : "ac-edge",
					"marker-end": `url(#${markerId})`,
				}),
			);
		});
		const activate = (n) => {
			svg.querySelectorAll(".ac-node.is-active").forEach((el) =>
				el.classList.remove("is-active"),
			);
			const target = svg.querySelector(`[data-node="${n.id}"]`);
			if (target) target.classList.add("is-active");
			onSelect(n);
		};
		nodes.forEach((n) => svg.appendChild(nodeEl(n, activate)));
		return svg;
	}

	window.PolyAcademySvg = {
		build,
		renderDiagram: (spec, onSelect) =>
			build(spec.id || spec.svgId, onSelect, { variant: spec.variant }),
	};
})();
