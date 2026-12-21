(() => {
	"use strict";

	function el(tag, attrs, text) {
		const node = document.createElement(tag);
		if (attrs) {
			Object.entries(attrs).forEach(([k, v]) => {
				if (v === undefined || v === null || v === false) return;
				if (k === "class") node.className = v;
				else if (v === true) node.setAttribute(k, "");
				else node.setAttribute(k, String(v));
			});
		}
		if (text !== undefined && text !== null) node.textContent = String(text);
		return node;
	}

	function showError(msg) {
		const banner = document.getElementById("error-banner");
		if (!banner) return;
		if (!msg) {
			banner.hidden = true;
			banner.textContent = "";
			return;
		}
		banner.textContent = String(msg);
		banner.hidden = false;
	}

	async function apiGet(path) {
		const resp = await fetch(path, { headers: { Accept: "application/json" } });
		let data = {};
		try {
			data = await resp.json();
		} catch (_) {
			data = { error: `Resposta invalida (HTTP ${resp.status})` };
		}
		if (!resp.ok) {
			throw new Error(data.error || `HTTP ${resp.status} em ${path}`);
		}
		return data;
	}

	async function apiPost(path, payload) {
		const resp = await fetch(path, {
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-PolyCTF-Request": "1",
			},
			body: JSON.stringify(payload || {}),
		});
		let data = {};
		try {
			data = await resp.json();
		} catch (_) {
			data = { error: `Resposta invalida (HTTP ${resp.status})` };
		}
		return { ok: resp.ok, status: resp.status, data };
	}

	function isSafeLoopbackUrl(raw) {
		try {
			const parsed = new URL(raw);
			const okProto = parsed.protocol === "http:" || parsed.protocol === "https:";
			const okHost = parsed.hostname === "127.0.0.1" || parsed.hostname === "localhost";
			return okProto && okHost;
		} catch (_) {
			return false;
		}
	}

	async function copyText(text) {
		if (!text) return false;
		if (navigator.clipboard && navigator.clipboard.writeText) {
			try {
				await navigator.clipboard.writeText(text);
				return true;
			} catch (_) {
				// fallback below
			}
		}
		const ta = document.createElement("textarea");
		ta.value = text;
		ta.style.position = "fixed";
		ta.style.left = "-9999px";
		document.body.appendChild(ta);
		ta.select();
		let ok = false;
		try {
			ok = document.execCommand("copy");
		} catch (_) {
			ok = false;
		}
		document.body.removeChild(ta);
		return ok;
	}

	window.PolyAPI = { el, showError, apiGet, apiPost, isSafeLoopbackUrl, copyText };
})();
