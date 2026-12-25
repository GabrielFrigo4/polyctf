(() => {
	"use strict";

	const HTML_TAGS = new Set([
		"a",
		"article",
		"aside",
		"button",
		"code",
		"details",
		"div",
		"footer",
		"form",
		"h1",
		"h2",
		"h3",
		"h4",
		"header",
		"hr",
		"input",
		"label",
		"li",
		"main",
		"nav",
		"ol",
		"optgroup",
		"option",
		"p",
		"pre",
		"section",
		"select",
		"span",
		"strong",
		"summary",
		"table",
		"tbody",
		"td",
		"textarea",
		"th",
		"thead",
		"tr",
		"ul",
	]);

	function appendChildSafe(node, child) {
		if (child === undefined || child === null || child === false) return;
		if (Array.isArray(child)) {
			child.forEach((c) => appendChildSafe(node, c));
		} else if (child instanceof Node) {
			node.appendChild(child);
		} else {
			node.appendChild(document.createTextNode(String(child)));
		}
	}

	function el(tag, attrs, content) {
		const node = document.createElement(tag);
		if (attrs) {
			Object.entries(attrs).forEach(([k, v]) => {
				if (v === undefined || v === null || v === false) return;
				if (k === "class") node.className = v;
				else if (v === true) node.setAttribute(k, "");
				else node.setAttribute(k, String(v));
			});
		}
		if (content !== undefined && content !== null) {
			if (Array.isArray(content) || content instanceof Node) {
				appendChildSafe(node, content);
			} else {
				node.textContent = String(content);
			}
		}
		return node;
	}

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

	function mount(node, ...kids) {
		node.replaceChildren(...kids.filter(Boolean));
		return node;
	}

	function box(tagOrClass, attrsOrKids, ...kids) {
		const isPlainObj =
			attrsOrKids !== null &&
			typeof attrsOrKids === "object" &&
			!(attrsOrKids instanceof Node) &&
			!Array.isArray(attrsOrKids);
		if (
			HTML_TAGS.has(tagOrClass) &&
			(isPlainObj || attrsOrKids === null || attrsOrKids === undefined)
		) {
			const node = el(tagOrClass, isPlainObj ? attrsOrKids : null);
			kids.forEach((k) => appendChildSafe(node, k));
			return node;
		}
		const node = el("div", { class: tagOrClass });
		appendChildSafe(node, attrsOrKids);
		kids.forEach((k) => appendChildSafe(node, k));
		return node;
	}

	function button(label, clsOrClick, clickOrCls, attrs) {
		let cls = "";
		let onClick = null;
		if (typeof clsOrClick === "function") {
			onClick = clsOrClick;
			cls = typeof clickOrCls === "string" ? clickOrCls : "";
		} else {
			cls = typeof clsOrClick === "string" ? clsOrClick : "";
			onClick = typeof clickOrCls === "function" ? clickOrCls : null;
		}
		const fullCls =
			cls.split(/\s+/).includes("btn") || cls.split(/\s+/).includes("pill")
				? cls
				: `btn ${cls}`.trim();
		const b = el("button", Object.assign({ type: "button", class: fullCls }, attrs), label);
		if (onClick) b.addEventListener("click", onClick);
		return b;
	}

	function bindRovingKeys(container, selector, orientation) {
		if (!container) return;
		const vert = orientation !== "horizontal";
		container.addEventListener("keydown", (evt) => {
			const prev = vert ? "ArrowUp" : "ArrowLeft";
			const next = vert ? "ArrowDown" : "ArrowRight";
			if (![prev, next, "Home", "End"].includes(evt.key)) return;
			const items = Array.from(container.querySelectorAll(selector)).filter(
				(x) => !x.disabled && !x.hidden,
			);
			if (!items.length) return;
			const idx = items.indexOf(document.activeElement);
			evt.preventDefault();
			let target = 0;
			if (evt.key === "Home") target = 0;
			else if (evt.key === "End") target = items.length - 1;
			else if (idx < 0) target = 0;
			else target = (idx + (evt.key === next ? 1 : -1) + items.length) % items.length;
			items[target].focus();
		});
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
