(() => {
	"use strict";

	const { el, box, button, apiGet } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	function isHardcore(store, osId) {
		const meta = store.cache.osCatalog[osId];
		return osId === "openbsd" || Boolean(meta && meta.hardcore);
	}

	function hostNotice(track, host) {
		if (track.host_os && track.host_os !== "any" && host && track.host_os !== host) {
			return `Esta trilha exige host ${track.host_os}; seu host detectado é ${host}. Prefira o modo Dry-Run ou uma trilha VM.`;
		}
		if (track.runtime && track.runtime !== "qemu") {
			return `Runtime ${track.runtime}: containers de sistema são opt-in e exigem host compatível.`;
		}
		return "";
	}

	function osCard(store, osId, selected, onPick) {
		const meta = store.cache.osCatalog[osId] || {};
		const card = button(
			"",
			`os-card${selected ? " is-selected" : ""}`,
			() => onPick(osId),
			{ "aria-pressed": selected ? "true" : "false", "data-os": osId },
		);
		card.append(el("strong", null, meta.display_name || osId));
		if (isHardcore(store, osId))
			card.append(el("span", { class: "pill pill-hardcore" }, "HARDCORE"));
		return card;
	}

	function leaksList(track) {
		const files = track.leak_files || [];
		if (!files.length) return null;
		const ul = el("ul", { class: "leak-list" });
		files.forEach((f) => {
			const a = el(
				"a",
				{
					href: `/api/leaks/${encodeURIComponent(track.id)}/${encodeURIComponent(f)}`,
					download: f,
					rel: "noopener noreferrer",
				},
				f,
			);
			ul.append(box("li", null, a));
		});
		return box("section", { class: "card" }, el("h2", null, "Leaks"), ul);
	}

	async function dossierCard(track) {
		const card = box("section", { class: "card" }, el("h2", null, "Dossiê"));
		if (!track.has_dossier) {
			card.append(el("p", { class: "muted" }, "Sem dossiê para esta trilha."));
			return card;
		}
		try {
			const data = await apiGet(`/api/dossier/${encodeURIComponent(track.id)}`);
			card.append(el("pre", { class: "doc" }, data.content || "Dossiê vazio."));
		} catch (err) {
			card.append(el("p", { class: "muted" }, err.message));
		}
		return card;
	}

	/** Render the pre-mission lobby for a track. */
	async function renderLobby(container, params) {
		const store = window.PolyStore;
		const track = await store.getTrack(params.trackId);
		const doctor = await apiGet("/api/doctor").catch(() => ({}));
		const oses =
			track.supported_oses && track.supported_oses.length
				? track.supported_oses
				: Object.keys(store.cache.osCatalog);
		const pick = {
			os: oses.includes(track.primary_os) ? track.primary_os : oses[0],
			level: 1,
		};
		const picker = el("div", { class: "os-grid", role: "group", "aria-label": "SO alvo" });
		const startBtn = button("", "btn-primary btn-start", () =>
			navigate(`#op/${track.id}/${pick.os}/${pick.level}`),
		);
		const levelSel = el("select", {
			class: "select",
			id: "lobby-level",
			"aria-label": "Nível",
		});
		(track.levels || []).forEach((l) =>
			levelSel.append(el("option", { value: l.number }, `L${l.number} ${l.title}`)),
		);
		levelSel.addEventListener("change", () => {
			pick.level = Number(levelSel.value);
		});

		const drawPicker = () => {
			picker.replaceChildren(
				...oses.map((id) =>
					osCard(store, id, id === pick.os, (v) => {
						pick.os = v;
						drawPicker();
					}),
				),
			);
			startBtn.textContent = `Iniciar Missão · ${pick.os}`;
		};
		drawPicker();

		const notice = hostNotice(track, doctor.host_os);
		const head = box(
			"header",
			{ class: "screen-head" },
			button("← Voltar", "btn-ghost", () =>
				navigate(track.mode === "oneshot" ? "#select/oneshot" : "#select/campaign"),
			),
			el("h1", null, track.codename),
		);
		const choose = box(
			"section",
			{ class: "card" },
			el("h2", null, "Escolha o SO alvo"),
			el("p", { class: "muted" }, track.summary),
			picker,
			notice ? el("p", { class: "notice", role: "note" }, notice) : null,
			box(
				"div",
				{ class: "row-between wrap" },
				box("label", { class: "label", for: "lobby-level" }, "Nível inicial"),
				levelSel,
			),
			startBtn,
		);
		container.append(
			box(
				"section",
				{ class: "screen" },
				head,
				choose,
				await dossierCard(track),
				leaksList(track),
			),
		);
	}

	window.PolyLobby = { render: renderLobby };
})();
