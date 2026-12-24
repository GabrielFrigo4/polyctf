(() => {
	"use strict";

	const { el, box, button, apiGet } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	async function lazy(panel, fn) {
		panel.replaceChildren(el("p", { class: "muted" }, "Carregando..."));
		try {
			panel.replaceChildren(await fn());
		} catch (err) {
			panel.replaceChildren(el("p", { class: "muted" }, err.message));
		}
	}

	function table(head, rows) {
		const t = el("table", { class: "matrix" });
		t.append(
			box(
				"thead",
				null,
				box("tr", null, ...head.map((h) => el("th", { scope: "col" }, h))),
			),
		);
		t.append(box("tbody", null, ...rows));
		return box("div", { class: "table-wrap" }, t);
	}

	async function compareView(track) {
		const data = await apiGet(`/api/compare/${encodeURIComponent(track.id)}`);
		const ids = data.os_ids || [];
		const rows = (data.levels || []).map((r) =>
			box(
				"tr",
				null,
				el("td", null, `L${r.level} ${r.title}`),
				...ids.map((id) => el("td", null, ((r.os_data || {})[id] || {}).note || "-")),
			),
		);
		return table(["Nível", ...ids], rows);
	}

	function matrixView(track, osId) {
		const store = window.PolyStore;
		const oses = track.supported_oses || [];
		const rows = (track.levels || []).map((l) =>
			box(
				"tr",
				null,
				el("td", null, `L${l.number} ${l.title}`),
				...oses.map((id) => {
					const solved = store.isSolved(track.id, id, l.number);
					const cls = `btn cell-btn${solved ? " pill-ok" : ""}${id === osId ? " btn-active" : ""}`;
					return box(
						"td",
						null,
						button(solved ? "OK" : "Abrir", cls, () =>
							navigate(`#op/${track.id}/${id}/${l.number}`),
						),
					);
				}),
			),
		);
		return box(
			"div",
			null,
			el("h3", null, "Matriz BinExp"),
			table(["Nível", ...oses], rows),
		);
	}

	function briefingPanel(track, level, osId) {
		const panel = box(
			"div",
			{ class: "intel-body" },
			el("p", null, level.briefing),
			el("h3", null, "O que muda neste SO?"),
			el(
				"div",
				{ class: "diff-box" },
				(level.os_notes && level.os_notes[osId]) ||
					"Sem notas específicas para este SO.",
			),
		);
		const slot = el("div", { class: "compare-slot" });
		const cmp = button("Comparar SOs", "", () => {
			if (slot.childElementCount) return slot.replaceChildren();
			lazy(slot, () => compareView(track));
		});
		panel.append(cmp, slot);
		if (track.section === "binexp") panel.append(matrixView(track, osId));
		return panel;
	}

	async function dossierPanel(track) {
		if (!track.has_dossier) return el("p", { class: "muted" }, "Sem dossiê.");
		const data = await apiGet(`/api/dossier/${encodeURIComponent(track.id)}`);
		return el("pre", { class: "doc" }, data.content || "Dossiê vazio.");
	}

	function leaksPanel(track) {
		const files = track.leak_files || [];
		if (!files.length) return el("p", { class: "muted" }, "Sem leaks.");
		return box(
			"ul",
			{ class: "leak-list" },
			...files.map((f) =>
				box(
					"li",
					null,
					el(
						"a",
						{
							href: `/api/leaks/${encodeURIComponent(track.id)}/${encodeURIComponent(f)}`,
							download: f,
							rel: "noopener noreferrer",
						},
						f,
					),
				),
			),
		);
	}

	/** Build the multi-volume almanac panel for a track. */
	function almanacPanel(track) {
		const wrap = el("div", { class: "almanac" });
		const body = el("pre", { class: "doc" });
		const nav = el("div", { class: "badge-row", role: "group", "aria-label": "Volumes" });
		const load = async (vol) => {
			const q = vol ? `?volume=${encodeURIComponent(vol)}` : "";
			try {
				const data = await apiGet(`/api/almanac/${encodeURIComponent(track.id)}${q}`);
				body.textContent = data.content || "Almanaque vazio.";
				nav.querySelectorAll("button").forEach((b) =>
					b.classList.toggle("btn-active", b.dataset.vol === (data.volume || "")),
				);
			} catch (err) {
				body.textContent = err.message;
			}
		};
		if (!track.has_almanac) return el("p", { class: "muted" }, "Sem almanaque.");
		(track.almanac_volumes || []).forEach((v) =>
			nav.append(button(v, "", () => load(v), { "data-vol": v })),
		);
		wrap.append(nav, body);
		load("");
		return wrap;
	}

	async function writeupPanel(track, osId, level) {
		const data = await apiGet(
			`/api/writeup/${encodeURIComponent(track.id)}/${encodeURIComponent(osId)}/${level.number}`,
		);
		if (!data.unlocked)
			return el(
				"p",
				{ class: "notice" },
				"Writeup bloqueado: resolva a flag deste nível.",
			);
		return el("pre", { class: "doc" }, data.content || "Sem writeup nesta trilha.");
	}

	/** Build the tabbed intel widget for the current op. */
	function render(track, level, osId) {
		const tabs = [
			{
				id: "briefing",
				label: "Briefing",
				build: () => briefingPanel(track, level, osId),
			},
			{ id: "dossier", label: "Dossiê", build: () => dossierPanel(track) },
			{ id: "leaks", label: "Leaks", build: () => leaksPanel(track) },
			{ id: "almanac", label: "Almanaque", build: () => almanacPanel(track) },
			{ id: "writeup", label: "Writeup", build: () => writeupPanel(track, osId, level) },
		];
		const list = el("div", {
			class: "tabs",
			role: "tablist",
			"aria-label": "Inteligência",
		});
		const panel = el("div", { class: "tab-panel", role: "tabpanel", tabindex: "0" });
		const buttons = tabs.map((t) => {
			const b = el(
				"button",
				{
					type: "button",
					class: "btn tab-btn",
					role: "tab",
					id: `tab-${t.id}`,
					"aria-selected": "false",
					tabindex: "-1",
				},
				t.label,
			);
			b.addEventListener("click", () => select(t));
			return b;
		});
		const select = (t) => {
			buttons.forEach((b, i) => {
				const on = tabs[i] === t;
				b.setAttribute("aria-selected", on ? "true" : "false");
				b.tabIndex = on ? 0 : -1;
				b.classList.toggle("btn-active", on);
			});
			panel.setAttribute("aria-labelledby", `tab-${t.id}`);
			lazy(panel, async () => t.build());
		};
		list.addEventListener("keydown", (evt) => {
			const dir = evt.key === "ArrowRight" ? 1 : evt.key === "ArrowLeft" ? -1 : 0;
			if (!dir) return;
			const i =
				(buttons.indexOf(document.activeElement) + dir + buttons.length) %
				buttons.length;
			buttons[i].focus();
			select(tabs[i]);
		});
		list.append(...buttons);
		select(tabs[0]);
		return box("section", { class: "card intel" }, list, panel);
	}

	window.PolyOpsIntel = { render, almanacPanel };
})();
