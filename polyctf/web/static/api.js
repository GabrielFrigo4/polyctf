(() => {
	"use strict";

	const { el, mount, box, button, bindRovingKeys } = window.PolyDOM;

	function getMeta(name) {
		const m = document.querySelector(`meta[name="${name}"]`);
		return m ? m.getAttribute("content") || "" : "";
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
			data = { error: `Resposta inválida (HTTP ${resp.status})` };
		}
		if (!resp.ok) {
			throw new Error(data.error || `HTTP ${resp.status} em ${path}`);
		}
		return data;
	}

	async function apiPost(path, payload, extraHeaders) {
		const headers = Object.assign(
			{ "Content-Type": "application/json", "X-PolyCTF-Request": "1" },
			extraHeaders || {},
		);
		const resp = await fetch(path, {
			method: "POST",
			headers,
			body: JSON.stringify(payload || {}),
		});
		let data = {};
		try {
			data = await resp.json();
		} catch (_) {
			data = { error: `Resposta inválida (HTTP ${resp.status})` };
		}
		return { ok: resp.ok, status: resp.status, data };
	}

	async function apiShutdown() {
		const token = getMeta("polyctf-shutdown-token");
		const res = await apiPost("/api/shutdown", {}, { "X-PolyCTF-Shutdown-Token": token });
		if (res.ok) {
			const root = document.getElementById("screen-root");
			if (root) {
				root.replaceChildren(
					box(
						"section",
						{ class: "screen screen-menu" },
						box(
							"div",
							{ class: "card" },
							el("h1", null, "PolyCTF encerrado"),
							el(
								"p",
								{ class: "muted" },
								"O servidor local foi desligado com segurança. Você já pode fechar esta aba.",
							),
						),
					),
				);
			}
			try {
				window.close();
			} catch (_) {
				/* browsers may block closing tabs not opened by script */
			}
		}
		return res;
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
		if (!text || !navigator.clipboard || !navigator.clipboard.writeText) return false;
		try {
			await navigator.clipboard.writeText(text);
			return true;
		} catch (_) {
			return false;
		}
	}

	window.PolyAPI = {
		el,
		getMeta,
		showError,
		api: apiGet,
		apiGet,
		apiPost,
		apiShutdown,
		isSafeLoopbackUrl,
		copyText,
		mount,
		box,
		button,
		bindRovingKeys,
	};
})();
