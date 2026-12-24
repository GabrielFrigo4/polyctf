(() => {
	"use strict";

	const NS = "http://www.w3.org/2000/svg";

	/**
	 * Cria um elemento SVG com atributos e texto opcional.
	 * @param {string} tag Nome do elemento SVG.
	 * @param {Object<string, string|number>} [attrs] Atributos.
	 * @param {string} [text] Conteudo textual.
	 * @returns {SVGElement} Elemento criado.
	 */
	function s(tag, attrs, text) {
		const node = document.createElementNS(NS, tag);
		Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, String(v)));
		if (text !== undefined) node.textContent = text;
		return node;
	}

	/**
	 * Cria as definicoes de marcador de seta.
	 * @returns {SVGDefsElement} Elemento defs.
	 */
	function defs() {
		const d = s("defs");
		const mk = s("marker", {
			id: "ac-arrow",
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

	/**
	 * Calcula os pontos de uma aresta entre dois nos.
	 * @param {object} a No de origem.
	 * @param {object} b No de destino.
	 * @returns {number[]} [x1, y1, x2, y2].
	 */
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

	/**
	 * Constroi um no interativo (focavel, role=button).
	 * @param {object} n Definicao do no.
	 * @param {function(object): void} activate Callback de ativacao.
	 * @returns {SVGGElement} Grupo do no.
	 */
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
		g.appendChild(
			s(
				"text",
				{
					x: n.x + n.w / 2,
					y: n.y + n.h / 2 + (two ? -3 : 4),
					class: "ac-label",
					"text-anchor": "middle",
				},
				n.label,
			),
		);
		if (two)
			g.appendChild(
				s(
					"text",
					{
						x: n.x + n.w / 2,
						y: n.y + n.h / 2 + 12,
						class: "ac-sub",
						"text-anchor": "middle",
					},
					n.sub,
				),
			);
		g.addEventListener("click", () => activate(n));
		g.addEventListener("keydown", (ev) => {
			if (ev.key !== "Enter" && ev.key !== " " && ev.key !== "Spacebar") return;
			ev.preventDefault();
			activate(n);
		});
		return g;
	}

	/**
	 * Constroi o diagrama SVG de um modulo da Academia.
	 * @param {string} moduleId Id do modulo (m1..m5).
	 * @param {function(object): void} onSelect Chamado com o no ativado.
	 * @param {{variant?: string}} [opts] Variante (modulo 3: SO selecionado).
	 * @returns {SVGSVGElement|null} Diagrama, ou null se o modulo nao existir.
	 */
	function build(moduleId, onSelect, opts) {
		const mod = window.PolyAcademyData.modules.find(
			(m) => m.id === moduleId || m.svgId === moduleId,
		);
		if (!mod) return null;
		const variant = mod.variants
			? mod.variants[(opts && opts.variant) || mod.variantOrder[0]]
			: null;
		const nodes = (mod.nodes || []).concat(mod.fixed || [], variant ? variant.nodes : []);
		const edges = (mod.edges || []).concat(variant ? variant.edges : []);
		const byId = new Map(nodes.map((n) => [n.id, n]));
		const svg = s("svg", {
			id: mod.svgId,
			viewBox: "0 0 880 380",
			class: "ac-svg",
			role: "group",
			"aria-label": `Diagrama: ${mod.title}`,
		});
		svg.appendChild(defs());
		(mod.bands || []).forEach(([x, y, w, h, label]) => {
			svg.appendChild(s("rect", { x, y, width: w, height: h, rx: 10, class: "ac-band" }));
			svg.appendChild(s("text", { x: x + 12, y: y + 18, class: "ac-band-label" }, label));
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
					"marker-end": "url(#ac-arrow)",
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

	window.PolyAcademySvg = { build };
})();
