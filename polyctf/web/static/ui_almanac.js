(() => {
	"use strict";

	const { el, box, button, bindRovingKeys } = window.PolyAPI;
	const { renderGlossaryTab, renderSystemsTab, renderToolsTab, renderIndexTab } =
		window.PolyAlmanacTabs;

	function renderManualsTab(tracks, initialTrackId) {
		const withAlm = tracks.filter((t) => t.has_almanac);
		if (!withAlm.length) {
			return box("almanac-pane", [
				el("p", { class: "muted" }, "Nenhum manual de operação disponível."),
			]);
		}
		const wrap = box("almanac-pane");
		const filterInput = el("input", {
			type: "search",
			class: "search-input",
			placeholder: "Buscar manual por nome do desafio ou trilha...",
		});
		const select = el("select", {
			class: "select-input",
			"aria-label": "Selecionar manual",
		});
		const chips = box("pill-row");
		const slot = box("manual-slot");
		let active = withAlm.find((t) => t.id === initialTrackId) || withAlm[0];

		function showTrack(track) {
			active = track;
			select.value = track.id;
			chips
				.querySelectorAll(".pill")
				.forEach((p) => p.classList.toggle("active", p.dataset.id === track.id));
			const almanacPanel = window.PolyOpsIntel && window.PolyOpsIntel.almanacPanel;
			if (typeof almanacPanel === "function") {
				slot.replaceChildren(almanacPanel(track, { hideGlobalLink: true }));
			} else {
				slot.replaceChildren(
					el("p", { class: "muted" }, "Painel de manuais indisponível no momento."),
				);
			}
		}

		function populateSelect(q) {
			select.replaceChildren();
			const filtered = withAlm.filter((t) => {
				if (!q) return true;
				const hay =
					`${t.id} ${t.codename || ""} ${t.title || ""} ${(t.focus || []).join(" ")}`.toLowerCase();
				return hay.includes(q);
			});
			const groups = [
				["Desafios", filtered.filter((t) => t.mode === "oneshot")],
				["Trilhas", filtered.filter((t) => t.mode !== "oneshot")],
			];
			groups.forEach(([label, items]) => {
				if (!items.length) return;
				const og = el("optgroup", { label });
				items.forEach((t) => {
					const vols = (t.almanac_volumes || []).length;
					const tag = vols > 1 ? ` (${vols} vols)` : "";
					og.appendChild(
						el("option", { value: t.id }, `${t.codename || t.id}${tag}`),
					);
				});
				select.appendChild(og);
			});
			if (filtered.length && !filtered.some((t) => t.id === active.id)) {
				showTrack(filtered[0]);
			} else if (active) {
				select.value = active.id;
			}
		}

		withAlm.slice(0, 6).forEach((t) => {
			const chip = button(t.codename || t.id, () => showTrack(t), "pill");
			chip.dataset.id = t.id;
			chips.appendChild(chip);
		});
		select.addEventListener("change", () => {
			const picked = withAlm.find((t) => t.id === select.value);
			if (picked) showTrack(picked);
		});
		filterInput.addEventListener("input", () =>
			populateSelect(filterInput.value.trim().toLowerCase()),
		);

		populateSelect("");
		wrap.append(filterInput, chips, select, slot);
		showTrack(active);
		return wrap;
	}

	async function renderAlmanac(root, paramsOrOpts) {
		const store = (paramsOrOpts && paramsOrOpts.store) || window.PolyStore;
		const router = (paramsOrOpts && paramsOrOpts.router) || window.PolyRouter;
		const params = (paramsOrOpts && paramsOrOpts.params) || paramsOrOpts || {};
		let tracks = store.get().tracks || [];
		if (!tracks.length) tracks = await store.loadTracks("all").catch(() => []);
		const term = (params && params.term) || "";
		const manualTrackId = (params && params.manualTrackId) || "";

		const wrap = box("screen-almanac");
		const header = box("screen-header", [
			button("← Menu", () => router.navigate("#menu"), "btn btn-ghost"),
			el("h1", {}, "Almanaque PolyCTF"),
		]);

		const tabs = [
			{
				id: "manuals",
				label: "Manuais de Desafios",
				render: () => renderManualsTab(tracks, manualTrackId),
			},
			{ id: "glossary", label: "Glossário", render: () => renderGlossaryTab(term) },
			{ id: "systems", label: "Sistemas e Mitigações", render: () => renderSystemsTab() },
			{ id: "tools", label: "AttackBox e Ferramentas", render: () => renderToolsTab() },
			{
				id: "index",
				label: "Índice Completo",
				render: () => renderIndexTab(tracks, router),
			},
		];

		const bar = el("div", { class: "tab-bar", role: "tablist" });
		const panel = box("almanac-body");
		const cache = new Map();

		function activate(id) {
			bar.querySelectorAll(".tab-btn").forEach((b) => {
				const on = b.dataset.tab === id;
				b.classList.toggle("active", on);
				b.setAttribute("aria-selected", on ? "true" : "false");
			});
			if (!cache.has(id)) {
				const def = tabs.find((t) => t.id === id);
				if (def) cache.set(id, def.render());
			}
			panel.replaceChildren(cache.get(id));
		}

		tabs.forEach((t) => {
			const b = el(
				"button",
				{ type: "button", class: "tab-btn", role: "tab", "data-tab": t.id },
				t.label,
			);
			b.addEventListener("click", () => activate(t.id));
			bar.appendChild(b);
		});
		bindRovingKeys(bar, ".tab-btn", "horizontal");

		wrap.append(header, bar, panel);
		root.replaceChildren(wrap);
		if (manualTrackId) activate("manuals");
		else if (term) activate("glossary");
		else activate("manuals");
	}

	window.PolyAlmanac = { render: renderAlmanac, renderAlmanac };
})();
