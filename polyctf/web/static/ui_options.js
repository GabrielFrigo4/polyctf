(() => {
	"use strict";

	const { el, box, button, apiGet, apiPost, apiShutdown } = window.PolyAPI;
	const { navigate } = window.PolyRouter;
	const {
		buildDoctorPanel,
		renderSmokeResult,
		buildDiagnosticPayload,
		formatDiagnosticText,
		downloadBlob,
	} = window.PolyOptionsDoctor;
	const { buildImportCard, buildMaintenanceCard } = window.PolyOptionsImport;

	function iconEl(name, size) {
		const uiIcon = window.PolyUIIcons && window.PolyUIIcons.uiIcon;
		return typeof uiIcon === "function" ? uiIcon(name, size || 16) : null;
	}

	function setBtnWithIcon(btn, iconName, label) {
		const svg = iconEl(iconName, 16);
		if (svg) btn.replaceChildren(svg, document.createTextNode(` ${label}`));
		else btn.textContent = label;
	}

	function buildAudioCard() {
		const sfx = window.PolySFX;
		const amb = window.PolyAmbient;
		const getSfxMuted = () =>
			sfx && sfx.isMuted
				? Boolean(sfx.isMuted())
				: sfx && sfx.getState
					? Boolean(sfx.getState().muted)
					: false;
		const getSfxVol = () =>
			sfx && sfx.getVolume
				? Number(sfx.getVolume())
				: sfx && sfx.getState
					? Number(sfx.getState().volume)
					: 0.35;
		const getAmbPlaying = () =>
			amb && amb.isPlaying
				? Boolean(amb.isPlaying())
				: amb && amb.getState
					? Boolean(amb.getState().running)
					: false;
		const getAmbVol = () =>
			amb && amb.getVolume
				? Number(amb.getVolume())
				: amb && amb.getState
					? Number(amb.getState().volume)
					: 0.18;

		const sfxToggle = button("", "btn btn-sm", () => {
			if (!sfx) return;
			if (sfx.toggleMute) sfx.toggleMute();
			else if (sfx.setMuted) sfx.setMuted(!getSfxMuted());
			const muted = getSfxMuted();
			setBtnWithIcon(sfxToggle, muted ? "mute" : "volume", muted ? "SFX: Mudo" : "SFX: Ligado");
			sfxToggle.setAttribute("aria-pressed", muted ? "false" : "true");
			if (!muted && window.PolyStore && window.PolyStore.playSfx) window.PolyStore.playSfx("click");
		});
		const initSfxMuted = getSfxMuted();
		setBtnWithIcon(sfxToggle, initSfxMuted ? "mute" : "volume", initSfxMuted ? "SFX: Mudo" : "SFX: Ligado");
		sfxToggle.setAttribute("aria-pressed", initSfxMuted ? "false" : "true");

		const testSfx = button("Testar SFX", "btn btn-sm", () => {
			if (window.PolyStore && window.PolyStore.playSfx) window.PolyStore.playSfx("flagCapture");
		});
		const sfxVol = el("input", {
			type: "range",
			min: "0",
			max: "1",
			step: "0.05",
			value: String(getSfxVol()),
			"aria-label": "Volume de efeitos sonoros",
		});
		sfxVol.addEventListener("input", () => {
			if (sfx && sfx.setVolume) sfx.setVolume(Number(sfxVol.value));
		});

		const ambToggle = button("", "btn btn-sm", () => {
			if (!amb) return;
			if (amb.toggle) amb.toggle();
			else if (getAmbPlaying() && amb.stop) amb.stop();
			else if (!getAmbPlaying() && amb.start) amb.start();
			const playing = getAmbPlaying();
			setBtnWithIcon(ambToggle, playing ? "music" : "mute", playing ? "Ambiente: Ligado" : "Ambiente: Mudo");
			ambToggle.setAttribute("aria-pressed", playing ? "true" : "false");
		});
		const initAmbPlaying = getAmbPlaying();
		setBtnWithIcon(ambToggle, initAmbPlaying ? "music" : "mute", initAmbPlaying ? "Ambiente: Ligado" : "Ambiente: Mudo");
		ambToggle.setAttribute("aria-pressed", initAmbPlaying ? "true" : "false");

		const ambVol = el("input", {
			type: "range",
			min: "0",
			max: "1",
			step: "0.05",
			value: String(getAmbVol()),
			"aria-label": "Volume do áudio ambiente",
		});
		ambVol.addEventListener("input", () => {
			if (amb && amb.setVolume) amb.setVolume(Number(ambVol.value));
		});
		return box(
			"div",
			{ class: "card" },
			el("h2", null, "Áudio Procedural"),
			box(
				"div",
				{ class: "audio-controls-grid" },
				box("div", { class: "audio-row" }, sfxToggle, el("span", null, "Volume SFX"), sfxVol, testSfx),
				box("div", { class: "audio-row" }, ambToggle, el("span", null, "Volume Ambiente"), ambVol),
			),
		);
	}

	function buildAchList(title, items, emptyText, statusHeader) {
		if (!items.length) return box("div", { class: "profile-sub" }, el("h3", null, title), el("p", { class: "muted" }, emptyText));
		const colStatus = statusHeader || "Status";
		const thead = box("thead", null, box("tr", null, el("th", { class: "ach-col-title" }, "Conquista"), el("th", { class: "ach-col-status" }, colStatus), el("th", { class: "ach-col-desc" }, "Critério")));
		const tbody = el("tbody");
		items.forEach((m) => {
			const pill = el("span", { class: `pill ${m.unlocked ? "pill-ok" : "pill-muted"}` }, m.unlocked ? "DESBLOQUEADA" : m.trackName || "BLOQUEADA");
			const star = iconEl(m.unlocked ? "starFilled" : "star", 14);
			const titleCell = box("td", { class: "ach-col-title" }, box("span", { class: "ach-title-wrap" }, star, document.createTextNode(star ? ` ${m.title}` : m.title)));
			tbody.append(box("tr", { class: m.unlocked ? "ach-row is-unlocked" : "ach-row is-locked" }, titleCell, box("td", { class: "ach-col-status" }, pill), box("td", { class: "ach-col-desc muted" }, m.desc || "")));
		});
		return box("div", { class: "profile-sub" }, el("h3", null, title), box("div", { class: "table-wrap ach-table-wrap" }, box("table", { class: "matrix ach-table" }, thead, tbody)));
	}

	function buildRanksTable(profile, ranks) {
		const thead = box("thead", null, box("tr", null, el("th", null, "Patente"), el("th", { class: "ranks-col-credits" }, "Créditos"), el("th", { class: "ranks-col-prog" }, "Progresso"), el("th", { class: "ranks-col-status" }, "Status")));
		const tbody = el("tbody");
		ranks.forEach((r) => {
			const reached = profile.credits >= r.minScore;
			const current = r.id === profile.rank.id;
			const pct = r.minScore > 0 ? Math.min(100, Math.round((profile.credits / r.minScore) * 100)) : 100;
			const label = current ? "ATUAL" : reached ? "ALCANÇADA" : `${pct}%`;
			const bar = el("progress", { class: `rank-bar ${reached || current ? "is-active" : ""}`.trim(), max: "100", value: String(pct), "aria-label": `${r.title}: ${pct}%` });
			tbody.append(box("tr", { class: current ? "rank-current" : reached ? "rank-reached" : "rank-locked" }, box("td", null, el("strong", null, r.title)), box("td", { class: "ranks-col-credits" }, `${r.minScore} créditos`), box("td", { class: "ranks-col-prog" }, bar), box("td", { class: "ranks-col-status" }, el("span", { class: `pill ${reached || current ? "pill-ok" : "pill-muted"}` }, label))));
		});
		return box("div", { class: "table-wrap ranks-table-wrap" }, box("table", { class: "matrix ranks-table" }, thead, tbody));
	}

	function buildProfileCard(tracks) {
		const profile = window.PolyStore.getProfile ? window.PolyStore.getProfile() : null;
		if (!profile) return null;
		const prog = window.PolyProgress || {};
		const ranks = Array.isArray(prog.RANKS) ? prog.RANKS : [];
		const custom = prog.collectCustomAchievements ? prog.collectCustomAchievements(tracks) : [];
		const nextInfo = profile.rank.nextTitle ? `Próxima patente: ${profile.rank.nextTitle} (${profile.rank.nextMinScore} créditos)` : "Patente máxima alcançada!";
		return box("div", { class: "card" }, box("div", { class: "row-between wrap" }, el("h2", null, `Patente: ${profile.rank.title}`), el("span", { class: "pill pill-ok" }, `${profile.credits} créditos`)), el("p", { class: "muted" }, nextInfo), buildRanksTable(profile, ranks), buildAchList("Conquistas Nativas da Engine", profile.medals || [], "Nenhuma conquista nativa disponível.", "Status"), buildAchList("Conquistas Customizadas de Trilhas/Desafios", custom, "Nenhuma conquista customizada declarada nas trilhas carregadas.", "Origem"));
	}

	async function renderOptions(container) {
		const latestTracks = (window.PolyStore && window.PolyStore.loadTracks)
			? await window.PolyStore.loadTracks("all").catch(() => [])
			: [];
		let latestDoctor = await apiGet("/api/doctor").catch(() => ({}));
		let latestSmoke = null;
		if (window.PolyApp && window.PolyApp.refreshDoctorPill)
			window.PolyApp.refreshDoctorPill(latestDoctor);

		const doctorSlot = el("div", { class: "doctor-slot" });
		doctorSlot.replaceChildren(buildDoctorPanel(latestDoctor));
		const smokeSlot = el("div", { class: "smoke-slot" });

		const refreshLabel = "Reexecutar diagnóstico";
		const refreshBtn = button(refreshLabel, "", async () => {
			refreshBtn.disabled = true;
			refreshBtn.textContent = "Executando diagnóstico...";
			latestDoctor = await apiGet("/api/doctor").catch(() => ({}));
			doctorSlot.replaceChildren(buildDoctorPanel(latestDoctor));
			if (window.PolyApp && window.PolyApp.refreshDoctorPill)
				window.PolyApp.refreshDoctorPill(latestDoctor);
			refreshBtn.disabled = false;
			refreshBtn.textContent = refreshLabel;
		});

		const smokeBtn = button("Testar ambiente agora", "btn-primary", async () => {
			smokeBtn.disabled = true;
			smokeBtn.textContent = "Testando...";
			const res = await apiPost("/api/doctor/smoke", {});
			smokeBtn.disabled = false;
			smokeBtn.textContent = "Testar ambiente novamente";
			if (res.ok) {
				latestSmoke = res.data;
				renderSmokeResult(smokeSlot, res.data);
			} else {
				smokeSlot.replaceChildren(el("p", { class: "muted" }, (res.data && res.data.error) || "Erro ao executar autoteste."));
			}
		});

		const exportTxtBtn = button("Exportar diagnóstico (.txt)", "btn-ghost", () => {
			const payload = buildDiagnosticPayload(latestDoctor, latestSmoke);
			downloadBlob("polyctf-diagnostico.txt", formatDiagnosticText(payload), "text/plain;charset=utf-8");
		});
		const exportJsonBtn = button("Exportar JSON", "btn-ghost", () => {
			const payload = buildDiagnosticPayload(latestDoctor, latestSmoke);
			downloadBlob("polyctf-diagnostico.json", `${JSON.stringify(payload, null, 2)}\n`, "application/json;charset=utf-8");
		});
		const themeBtn = button("Alternar tema claro e escuro", "", () => window.PolyStore.toggleTheme());
		const resetBtn = button("Esquecer última operação", "btn-warn", () => {
			window.PolyStore.clearLastOp();
			resetBtn.textContent = "Última operação esquecida";
			setTimeout(() => { resetBtn.textContent = "Esquecer última operação"; }, 3000);
		});

		let armed = false;
		const shutdownBtn = button("Encerrar servidor local", "btn-warn", async () => {
			if (!armed) {
				armed = true;
				shutdownBtn.textContent = "Confirmar encerramento";
				setTimeout(() => { armed = false; shutdownBtn.textContent = "Encerrar servidor local"; }, 4000);
				return;
			}
			await apiShutdown();
		});

		const backBtn = button("", "btn-ghost", () => navigate("#menu"));
		setBtnWithIcon(backBtn, "arrowLeft", "Menu");

		container.append(
			box(
				"section", { class: "screen" },
				box("header", { class: "screen-head" }, backBtn, el("h1", null, "Opções e Diagnóstico")),
				buildProfileCard(latestTracks),
				buildAudioCard(),
				box("div", { class: "card" }, doctorSlot, box("div", { class: "actions-row doctor-actions" }, smokeBtn, refreshBtn, exportTxtBtn, exportJsonBtn), smokeSlot),
				buildImportCard(),
				buildMaintenanceCard(latestDoctor.version),
				box("div", { class: "card" }, el("h2", null, "Preferências e sessão"), box("div", { class: "actions-row" }, themeBtn, resetBtn, shutdownBtn)),
			),
		);
	}

	window.PolyOptions = { render: renderOptions };
})();
