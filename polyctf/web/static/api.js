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

	/** Copy text to the clipboard; resolves true on success. */
	async function copyText(text) {
		if (!text || !navigator.clipboard || !navigator.clipboard.writeText) return false;
		try {
			await navigator.clipboard.writeText(text);
			return true;
		} catch (_) {
			return false;
		}
	}

	/** Replace the children of a node and return it. */
	function mount(node, ...kids) {
		node.replaceChildren(...kids.filter(Boolean));
		return node;
	}

	/** Build an element with children appended. */
	function box(tag, attrs, ...kids) {
		const node = el(tag, attrs);
		kids.filter(Boolean).forEach((k) =>
			node.appendChild(typeof k === "string" ? document.createTextNode(k) : k),
		);
		return node;
	}

	/** Build a button wired to a click handler. */
	function button(label, cls, onClick, attrs) {
		const b = el(
			"button",
			Object.assign({ type: "button", class: `btn ${cls || ""}`.trim() }, attrs),
			label,
		);
		if (onClick) b.addEventListener("click", onClick);
		return b;
	}

	window.PolyAPI = {
		el,
		showError,
		apiGet,
		apiPost,
		isSafeLoopbackUrl,
		copyText,
		mount,
		box,
		button,
	};
})();
