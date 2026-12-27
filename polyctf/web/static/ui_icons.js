(() => {
	"use strict";

	const SVG_NS = "http://www.w3.org/2000/svg";

	const GLYPHS = {
		folder: [["path", { d: "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" }]],
		shield: [["path", { d: "M12 3l7 3v5c0 4.5-3 8.2-7 10-4-1.8-7-5.5-7-10V6z" }], ["path", { d: "M9 12l2 2 4-4" }]],
		flag: [["path", { d: "M5 21V4" }], ["path", { d: "M5 5h12l-2.5 4L17 13H5" }]],
		lock: [["rect", { x: "5", y: "11", width: "14", height: "9", rx: "2" }], ["path", { d: "M8 11V8a4 4 0 0 1 8 0v3" }]],
		terminal: [["rect", { x: "3", y: "4", width: "18", height: "16", rx: "2" }], ["path", { d: "M7 9l3 3-3 3M12 15h5" }]],
		check: [["path", { d: "M5 12.5l4.5 4.5L19 7.5" }]],
		alert: [["path", { d: "M12 3l9 16H3z" }], ["path", { d: "M12 9v4M12 16h.01" }]],
		download: [["path", { d: "M12 4v11M7 10l5 5 5-5M5 19h14" }]],
		volume: [["path", { d: "M4 10h4l5-4v12l-5-4H4z" }], ["path", { d: "M16 8.5a5 5 0 0 1 0 7M18.8 6a8.5 8.5 0 0 1 0 12" }]],
		mute: [["path", { d: "M4 10h4l5-4v12l-5-4H4z" }], ["path", { d: "M16 9l5 6M21 9l-5 6" }]],
		stamp: [["path", { d: "M9 4h6a1 1 0 0 1 1 1v2a3 3 0 0 1-2 2.8V12h4a2 2 0 0 1 2 2v3H4v-3a2 2 0 0 1 2-2h4V9.8A3 3 0 0 1 8 7V5a1 1 0 0 1 1-1z" }], ["path", { d: "M5 20h14" }]],
		trophy: [["path", { d: "M7 4h10v5a5 5 0 0 1-10 0z" }], ["path", { d: "M7 6H4v2a3 3 0 0 0 3 3M17 6h3v2a3 3 0 0 1-3 3M12 14v4M8 20h8M10 18h4" }]],
		cpu: [["rect", { x: "7", y: "7", width: "10", height: "10", rx: "1.5" }], ["path", { d: "M10 4v3M14 4v3M10 17v3M14 17v3M4 10h3M4 14h3M17 10h3M17 14h3" }]],
		book: [["path", { d: "M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z" }], ["path", { d: "M6 19h13v2H6a2 2 0 0 1-2-2" }]],
		compass: [["circle", { cx: "12", cy: "12", r: "9" }], ["polygon", { points: "15.5,8.5 13.5,13.5 8.5,15.5 10.5,10.5" }]],
		play: [["polygon", { points: "7,5 19,12 7,19" }]],
		pause: [["rect", { x: "6", y: "5", width: "4", height: "14", rx: "1" }], ["rect", { x: "14", y: "5", width: "4", height: "14", rx: "1" }]],
		search: [["circle", { cx: "11", cy: "11", r: "7" }], ["path", { d: "M20 20l-3.8-3.8" }]],
		gear: [["circle", { cx: "12", cy: "12", r: "3" }], ["path", { d: "M12 3v2M12 19v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M3 12h2M19 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" }]],
		star: [["polygon", { points: "12,3 14.8,8.7 21,9.6 16.5,14 17.6,20.2 12,17.2 6.4,20.2 7.5,14 3,9.6 9.2,8.7" }]],
		starFilled: [["polygon", { points: "12,3 14.8,8.7 21,9.6 16.5,14 17.6,20.2 12,17.2 6.4,20.2 7.5,14 3,9.6 9.2,8.7", fill: "currentColor" }]],
		key: [["circle", { cx: "8", cy: "12", r: "4" }], ["path", { d: "M12 12h9M17 12v3M20 12v2" }]],
		network: [["circle", { cx: "12", cy: "5", r: "2.2" }], ["circle", { cx: "5.5", cy: "18", r: "2.2" }], ["circle", { cx: "18.5", cy: "18", r: "2.2" }], ["path", { d: "M10.7 7L6.8 15.8M13.3 7l3.9 8.8M7.7 18h8.6" }]],
		info: [["circle", { cx: "12", cy: "12", r: "9" }], ["path", { d: "M12 10v6M12 7h.01" }]],
		arrowRight: [["path", { d: "M5 12h14M13 6l6 6-6 6" }]],
		arrowLeft: [["path", { d: "M19 12H5M11 6l-6 6 6 6" }]],
		close: [["path", { d: "M6 6l12 12M18 6L6 18" }]],
		cross: [["path", { d: "M6 6l12 12M18 6L6 18" }]],
		chevronUp: [["path", { d: "M6 15l6-6 6 6" }]],
		chevronDown: [["path", { d: "M6 9l6 6 6-6" }]],
		chevronsUpDown: [["path", { d: "M7 15l5 5 5-5M7 9l5-5 5 5" }]],
		refresh: [["path", { d: "M20 12a8 8 0 1 1-2.34-5.66L20 8.5M20 4v4.5h-4.5" }]],
		music: [["path", { d: "M9 18V6l11-2v12" }], ["circle", { cx: "6.5", cy: "18", r: "2.5" }], ["circle", { cx: "17.5", cy: "16", r: "2.5" }]],
		layers: [["polygon", { points: "12,3 3,8 12,13 21,8" }], ["path", { d: "M3 13l9 5 9-5M3 17l9 5 9-5" }]],
	};

	function uiIcon(name, size) {
		const s = Math.max(10, Math.min(96, Number(size) || 16));
		const svg = document.createElementNS(SVG_NS, "svg");
		svg.setAttribute("viewBox", "0 0 24 24");
		svg.setAttribute("width", String(s));
		svg.setAttribute("height", String(s));
		svg.setAttribute("fill", "none");
		svg.setAttribute("stroke", "currentColor");
		svg.setAttribute("stroke-width", "1.9");
		svg.setAttribute("stroke-linecap", "round");
		svg.setAttribute("stroke-linejoin", "round");
		svg.setAttribute("aria-hidden", "true");
		svg.setAttribute("class", `ui-icon ui-icon-${String(name || "info").replace(/[^a-zA-Z0-9-]/g, "")}`);

		const shapes = GLYPHS[name] || GLYPHS.info;
		for (let i = 0; i < shapes.length; i += 1) {
			const [tag, attrs] = shapes[i];
			const node = document.createElementNS(SVG_NS, tag);
			const keys = Object.keys(attrs);
			for (let j = 0; j < keys.length; j += 1) {
				node.setAttribute(keys[j], attrs[keys[j]]);
			}
			svg.appendChild(node);
		}
		return svg;
	}

	window.PolyUIIcons = {
		uiIcon,
		ICON_NAMES: Object.freeze(Object.keys(GLYPHS)),
	};
})();
