(() => {
	"use strict";

	const registry = [];

	function compilePattern(pattern) {
		const clean = String(pattern || "").replace(/^#/, "");
		const parts = clean.split("/").filter(Boolean);
		return {
			pattern: clean,
			parts,
			match(path) {
				const segs = path.split("/").filter(Boolean);
				if (segs.length !== parts.length) return null;
				const params = {};
				for (let i = 0; i < parts.length; i += 1) {
					if (parts[i].startsWith(":")) {
						params[parts[i].slice(1)] = decodeURIComponent(segs[i]);
					} else if (parts[i] !== segs[i]) {
						return null;
					}
				}
				return params;
			},
		};
	}

	function register(pattern, handler) {
		registry.push({ compiled: compilePattern(pattern), handler });
	}

	function resolve() {
		const root = document.getElementById("screen-root");
		if (!root) return;
		const raw = (window.location.hash || "#menu").replace(/^#/, "") || "menu";
		for (const entry of registry) {
			const params = entry.compiled.match(raw);
			if (params !== null) {
				root.replaceChildren();
				document.dispatchEvent(
					new CustomEvent("poly:route", { detail: { path: raw, params } }),
				);
				entry.handler(root, params);
				return;
			}
		}
		const fallback = registry.find((r) => r.compiled.pattern === "menu");
		if (fallback) {
			root.replaceChildren();
			document.dispatchEvent(
				new CustomEvent("poly:route", { detail: { path: "menu", params: {} } }),
			);
			fallback.handler(root, {});
		}
	}

	function navigate(hash) {
		const target = hash.startsWith("#") ? hash : `#${hash}`;
		if (window.location.hash === target) {
			resolve();
		} else {
			window.location.hash = target;
		}
	}

	function start() {
		window.addEventListener("hashchange", resolve);
		resolve();
	}

	window.PolyRouter = { register, navigate, start, resolve };
})();
