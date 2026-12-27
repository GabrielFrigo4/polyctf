(() => {
	"use strict";

	const MAX_TEXT = 420;
	const modules = [];

	function node(id, box, label, sub, text, cls) {
		return {
			id,
			x: box[0],
			y: box[1],
			w: box[2],
			h: box[3],
			label,
			sub,
			text,
			cls: cls || "",
		};
	}

	function edge(from, to, dashed) {
		return [from, to, Boolean(dashed)];
	}

	function col(x, id, head, htext, subs, width) {
		const w = width || 195;
		return [node(id, [x, 20, w, 50], head[0], head[1], htext, "hd")].concat(
			subs.map((s, i) => node(id + i, [x, 86 + i * 52, w, 42], s[0], s[1], s[2], "")),
		);
	}

	function sanity() {
		const bad = [];
		const checkGroup = (modId, group) => {
			const seen = new Set();
			group.forEach((n) => {
				if (seen.has(n.id)) bad.push(`${modId}: id duplicado ${n.id}`);
				seen.add(n.id);
				if (n.text.length > MAX_TEXT) bad.push(`${modId}/${n.id}: ${n.text.length} > ${MAX_TEXT}`);
			});
		};
		modules.forEach((m) => {
			const base = (m.nodes || []).concat(m.fixed || []);
			const variants = Object.values(m.variants || {});
			if (!variants.length) return checkGroup(m.id, base);
			variants.forEach((v) => checkGroup(m.id, base.concat(v.nodes || [])));
		});
		return bad;
	}

	function clampModule(mod) {
		const clamp = (n) => {
			if (n.text.length > MAX_TEXT) {
				n.text = `${n.text.slice(0, MAX_TEXT - 1)}…`;
			}
		};
		(mod.nodes || []).forEach(clamp);
		(mod.fixed || []).forEach(clamp);
		Object.values(mod.variants || {}).forEach((v) => v.nodes.forEach(clamp));
	}

	function register(mod) {
		modules.push(mod);
		const problems = sanity();
		if (problems.length) {
			console.error("PolyAcademyData:", problems.join("; "));
			clampModule(mod);
		}
	}

	window.PolyAcademyData = { modules, MAX_TEXT, node, edge, col, sanity, register };
})();
