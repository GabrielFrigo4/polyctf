(() => {
	"use strict";

	const routes = [];
	let root = null;
	let token = 0;

	/** Register a handler for a hash pattern such as "lobby/:trackId". */
	function register(pattern, handler) {
		const keys = [];
		const src = pattern
			.split("/")
			.map((seg) => {
				if (seg.startsWith(":")) {
					keys.push(seg.slice(1));
					return "([^/]+)";
				}
				return seg.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
			})
			.join("/");
		routes.push({ re: new RegExp(`^${src}$`), keys, handler });
	}

	function navigate(hash) {
		const target = hash.startsWith("#") ? hash : `#${hash}`;
		if (window.location.hash === target) dispatch();
		else window.location.hash = target;
	}

	/** Current route path without the leading "#". */
	function currentPath() {
		return decodeURIComponent((window.location.hash || "#menu").slice(1)) || "menu";
	}

	async function dispatch() {
		if (!root) return;
		const path = currentPath();
		const mine = ++token;
		for (const route of routes) {
			const m = route.re.exec(path);
			if (!m) continue;
			const params = {};
			route.keys.forEach((k, i) => {
				params[k] = decodeURIComponent(m[i + 1]);
			});
			root.replaceChildren();
			document.dispatchEvent(new CustomEvent("poly:route", { detail: { path } }));
			window.scrollTo(0, 0);
			try {
				await route.handler(root, params, () => mine === token);
			} catch (err) {
				window.PolyAPI.showError(err.message);
			}
			return;
		}
		navigate("#menu");
	}

	function start() {
		root = document.getElementById("screen-root");
		window.addEventListener("hashchange", dispatch);
		dispatch();
	}

	window.PolyRouter = { register, navigate, start, currentPath };
})();
