(() => {
	"use strict";

	const ROUTES = [
		{ name: "menu", match: (h) => h === "" || h === "#menu" },
		{ name: "select", match: (h) => h.startsWith("#select/"), parse: (h) => ({ mode: h.slice(8) }) },
		{ name: "academy", match: (h) => h === "#academy" },
		{ name: "prologue", match: (h) => h === "#prologue" },
		{ name: "almanac", match: (h) => h === "#almanac" || h.startsWith("#almanac/"), parse: (h) => {
			if (h.startsWith("#almanac/manual/")) {
				return { manualTrackId: decodeURIComponent(h.slice(16)) };
			}
			return { term: h.startsWith("#almanac/") ? decodeURIComponent(h.slice(9)) : "" };
		} },
		{ name: "options", match: (h) => h === "#options" },
		{ name: "op", match: (h) => h.startsWith("#op/"), parse: (h) => ({ id: h.slice(4) }) },
	];

	function createRouter(onRoute) {
		function resolve() {
			const hash = window.location.hash || "#menu";
			for (const route of ROUTES) {
				if (route.match(hash)) {
					onRoute(route.name, route.parse ? route.parse(hash) : {});
					return;
				}
			}
			onRoute("menu", {});
		}

		function navigate(hash) {
			if (window.location.hash === hash) {
				resolve();
			} else {
				window.location.hash = hash;
			}
		}

		window.addEventListener("hashchange", resolve);
		return { resolve, navigate };
	}

	window.PolyRouter = { createRouter };
})();
