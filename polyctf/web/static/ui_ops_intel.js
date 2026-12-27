(() => {
	"use strict";

	const { el, box, bindRovingKeys } = window.PolyAPI;
	const { briefingPanel, dossierPanel, almanacPanel, writeupPanel } = window.PolyOpsDossier;
	const { leaksPanel, microObjectivesPanel, fieldNotesPanel, tutorialPanel } =
		window.PolyOpsTabs;

	function computeStamp(track, osId) {
		const store = window.PolyStore;
		const levels = (track.levels || []).map((l) => l.number);
		if (!levels.length) return { label: "CONFIDENCIAL", cls: "stamp-secret" };
		const solvedForOs = levels.filter((n) => store.isSolved(track.id, osId, n)).length;
		if (solvedForOs >= levels.length) {
			return { label: "CONCLUÍDO", cls: "stamp-done" };
		}
		if (solvedForOs > 0) {
			return { label: "COMPROMETIDO", cls: "stamp-compromised" };
		}
		const rt = store.cache && store.cache.runtime;
		const active =
			rt &&
			Array.isArray(rt.instances) &&
			rt.instances.some((i) => i.track_id === track.id && i.os_id === osId);
		if (active) return { label: "EM ANDAMENTO", cls: "stamp-active" };
		return { label: "CONFIDENCIAL", cls: "stamp-secret" };
	}

	function buildStampEl(track, osId) {
		const st = computeStamp(track, osId);
		return el(
			"span",
			{
				class: `binder-stamp ${st.cls}`,
				"data-stamp": st.label,
				"aria-label": `Status da operação: ${st.label}`,
			},
			st.label,
		);
	}

	function buildIntelTabs(track, levelOrSolved, osId, hqCard) {
		const solvedKeys = levelOrSolved instanceof Set ? levelOrSolved : null;
		const level =
			levelOrSolved && !(levelOrSolved instanceof Set) && levelOrSolved.number
				? levelOrSolved
				: (track.levels && track.levels[0]) || { number: 1 };

		const tabs = [
			{
				id: "briefing",
				label: "Missão",
				render: () => briefingPanel(track, solvedKeys, osId),
			},
			{
				id: "leaks",
				label: "Evidências",
				render: () => leaksPanel(track),
			},
			{
				id: "objectives",
				label: "Micro-objetivos",
				render: () => microObjectivesPanel(track),
			},
			{
				id: "notes",
				label: "Diário de Campo",
				render: () => fieldNotesPanel(track),
			},
			{
				id: "tutorial",
				label: "Guia Passo a Passo",
				render: () => tutorialPanel(track, level),
			},
		];
		if (track.has_almanac) {
			tabs.push({ id: "almanac", label: "Almanaque", render: () => almanacPanel(track) });
		}
		if (track.has_dossier) {
			tabs.push({ id: "dossier", label: "Dossiê", render: () => dossierPanel(track) });
		}
		tabs.push({ id: "writeup", label: "Solução Comentada", render: () => writeupPanel(track, osId) });
		if (hqCard) {
			tabs.push({ id: "hq", label: "Operador HQ", render: () => hqCard });
		}

		const card = box("card intel-card binder-shell");
		const stampEl = buildStampEl(track, osId);
		const head = box("binder-head", [
			box("binder-title-group", [
				el("span", { class: "binder-eyebrow" }, "FICHÁRIO DE OPERAÇÃO"),
				el("strong", null, track.codename || track.id),
			]),
			stampEl,
		]);
		const list = el("div", {
			class: "tab-bar binder-tabs",
			role: "tablist",
			"aria-label": "Fichário da operação",
		});
		const panel = el("div", { class: "tab-panel binder-page", role: "tabpanel" });
		const rendered = new Map();

		function activate(tabId, silent) {
			list.querySelectorAll(".tab-btn").forEach((b) => {
				const on = b.dataset.tab === tabId;
				b.classList.toggle("active", on);
				b.setAttribute("aria-selected", on ? "true" : "false");
				b.tabIndex = on ? 0 : -1;
			});
			if (!rendered.has(tabId)) {
				const def = tabs.find((t) => t.id === tabId);
				if (def) rendered.set(tabId, def.render());
			}
			panel.replaceChildren(rendered.get(tabId));
			if (!silent) window.PolyStore.playSfx("click");
		}

		tabs.forEach((t, idx) => {
			const b = el(
				"button",
				{
					type: "button",
					class: `tab-btn${idx === 0 ? " active" : ""}`,
					role: "tab",
					"data-tab": t.id,
					"aria-selected": idx === 0 ? "true" : "false",
					tabindex: idx === 0 ? "0" : "-1",
				},
				t.label,
			);
			b.addEventListener("click", () => activate(t.id, false));
			list.appendChild(b);
		});
		bindRovingKeys(list, ".tab-btn", "horizontal");
		card.append(head, list, panel);
		activate(tabs[0].id, true);
		window.PolyStore.playSfx("folderOpen");
		return card;
	}

	window.PolyOpsIntel = {
		buildIntelTabs,
		almanacPanel,
		computeStamp,
		render: buildIntelTabs,
	};
})();
