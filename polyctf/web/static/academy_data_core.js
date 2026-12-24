(() => {
	"use strict";

	const MAX_TEXT = 180;
	const modules = [];

	/**
	 * Cria a definicao de um no de diagrama.
	 * @param {string} id Identificador unico dentro do modulo.
	 * @param {number[]} box Retangulo [x, y, largura, altura] no viewBox.
	 * @param {string} label Titulo curto do no.
	 * @param {string} sub Subtitulo curto.
	 * @param {string} text Texto do painel lateral (ate 180 caracteres).
	 * @param {string} [cls] Classe visual adicional.
	 * @returns {object} No normalizado.
	 */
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

	/**
	 * Constroi uma coluna de nos com cabecalho e subitens empilhados.
	 * @param {number} x Coordenada X da coluna.
	 * @param {string} id Prefixo dos ids.
	 * @param {string[]} head Par [titulo, subtitulo].
	 * @param {string} htext Texto do cabecalho.
	 * @param {Array<string[]>} subs Lista de [titulo, subtitulo, texto].
	 * @returns {object[]} Nos da coluna.
	 */
	function col(x, id, head, htext, subs) {
		return [node(id, [x, 20, 195, 50], head[0], head[1], htext, "hd")].concat(
			subs.map((s, i) => node(id + i, [x, 85 + i * 45, 195, 38], s[0], s[1], s[2], "")),
		);
	}

	/**
	 * Lista violacoes de integridade dos dados carregados.
	 * @returns {string[]} Mensagens de violacao (vazio se integro).
	 */
	function sanity() {
		const bad = [];
		modules.forEach((m) => {
			const all = m.nodes ? m.nodes.slice() : [];
			(m.fixed || []).forEach((n) => all.push(n));
			Object.values(m.variants || {}).forEach((v) => v.nodes.forEach((n) => all.push(n)));
			const seen = new Set();
			all.forEach((n) => {
				if (seen.has(n.id)) bad.push(`${m.id}: id duplicado ${n.id}`);
				seen.add(n.id);
				if (n.text.length > MAX_TEXT) {
					bad.push(`${m.id}/${n.id}: ${n.text.length} > ${MAX_TEXT}`);
				}
			});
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

	/**
	 * Registra um modulo da Academia validando o limite de texto.
	 * @param {object} mod Definicao do modulo.
	 * @returns {void}
	 */
	function register(mod) {
		modules.push(mod);
		const problems = sanity();
		if (problems.length) {
			console.error("PolyAcademyData:", problems.join("; "));
			clampModule(mod);
		}
	}

	window.PolyAcademyData = { modules, MAX_TEXT, node, col, sanity, register };
})();
