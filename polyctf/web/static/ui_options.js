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
	const { buildImportCard } = window.PolyOptionsImport;

	function buildAudioCard() {
		const sfx = window.PolySFX;
		const amb = window.PolyAmbient;
		const sfxToggle = button(
			sfx && sfx.isMuted && sfx.isMuted() ? "SFX: Mudo" : "SFX: Ligado",
			"",
			() => {
				if (!sfx) return;
				const next = !(sfx.isMuted ? sfx.isMuted() : false);
				if (sfx.setMuted) sfx.setMuted(next);
				sfxToggle.textContent = next ? "SFX: Mudo" : "SFX: Ligado";
				if (!next) window.PolyStore.playSfx("click");
			},
		);
		const sfxVol = el("input", {
			type: "range",
			min: "0",
			max: "1",
			step: "0.05",
			value: String((sfx && sfx.getVolume && sfx.getVolume()) || 0.5),
			"aria-label": "Volume de efeitos sonoros (SFX)",
		});
		sfxVol.addEventListener("input", () => {
			if (sfx && sfx.setVolume) sfx.setVolume(Number(sfxVol.value));
		});
		const ambToggle = button(
			amb && amb.isPlaying && amb.isPlaying() ? "Ambiente: Ligado" : "Ambiente: Mudo",
			"",
			() => {
				if (!amb) return;
				const playing = amb.isPlaying ? amb.isPlaying() : false;
				if (playing && amb.stop) amb.stop();
				else if (!playing && amb.start) amb.start();
				ambToggle.textContent = !playing ? "Ambiente: Ligado" : "Ambiente: Mudo";
			},
		);
		const ambVol = el("input", {
			type: "range",
			min: "0",
			max: "1",
			step: "0.05",
			value: String((amb && amb.getVolume && amb.getVolume()) || 0.3),
			"aria-label": "Volume do áudio ambiente",
		});
		ambVol.addEventListener("input", () => {
			if (amb && amb.setVolume) amb.setVolume(Number(ambVol.value));
		});
		return box(
			"div",
			{ class: "card" },
			el("h2", null, "Áudio Procedural (Web Audio API)"),
			box(
				"div",
				{ class: "audio-controls-grid" },
				box("div", { class: "audio-row" }, sfxToggle, el("span", null, "Volume SFX"), sfxVol),
				box(
					"div",
					{ class: "audio-row" },
					ambToggle,
					el("span", null, "Volume Ambiente"),
					ambVol,
				),
			),
		);
	}

	function buildProfileCard() {
		const profile = window.PolyStore.getProfile ? window.PolyStore.getProfile() : null;
		if (!profile) return null;
		const medalsRow = box("div", { class: "badge-row" });
		profile.medals.forEach((m) => {
			medalsRow.append(
				el(
					"span",
					{
						class: `pill ${m.unlocked ? "pill-ok" : "pill-muted"}`,
						title: m.desc,
					},
					`${m.unlocked ? "★" : "☆"} ${m.title}`,
				),
			);
		});
		const nextInfo = profile.rank.nextTitle
			? `Próxima patente: ${profile.rank.nextTitle} (${profile.rank.nextMinScore} créditos)`
			: "Patente máxima alcançada!";
		return box(
			"div",
			{ class: "card" },
			box(
				"div",
				{ class: "row-between wrap" },
				el("h2", null, `Patente: ${profile.rank.title}`),
				el("span", { class: "pill pill-ok" }, `${profile.credits} créditos`),
			),
			el("p", { class: "muted" }, nextInfo),
			medalsRow,
		);
	}

	async function renderOptions(container) {
		let latestDoctor = await apiGet("/api/doctor").catch(() => ({}));
		let latestSmoke = null;
		if (window.PolyApp && window.PolyApp.refreshDoctorPill)
			window.PolyApp.refreshDoctorPill(latestDoctor);

		const doctorSlot = el("div", { class: "doctor-slot" });
		doctorSlot.replaceChildren(buildDoctorPanel(latestDoctor));
		const smokeSlot = el("div", { class: "smoke-slot" });

		const refreshLabel = "Re-executar diagnóstico (polyctf doctor)";
		const refreshBtn = button(refreshLabel, "", async () => {
			refreshBtn.disabled = true;
			refreshBtn.textContent = "Executando polyctf doctor...";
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
				smokeSlot.replaceChildren(
					el(
						"p",
						{ class: "muted" },
						(res.data && res.data.error) || "Erro ao executar autoteste.",
					),
				);
			}
		});

		const exportTxtBtn = button("Exportar diagnóstico (.txt)", "btn-ghost", () => {
			const payload = buildDiagnosticPayload(latestDoctor, latestSmoke);
			downloadBlob(
				"polyctf-diagnostico.txt",
				formatDiagnosticText(payload),
				"text/plain;charset=utf-8",
			);
		});
		const exportJsonBtn = button("Exportar JSON", "btn-ghost", () => {
			const payload = buildDiagnosticPayload(latestDoctor, latestSmoke);
			downloadBlob(
				"polyctf-diagnostico.json",
				`${JSON.stringify(payload, null, 2)}\n`,
				"application/json;charset=utf-8",
			);
		});

		const themeBtn = button("Alternar tema claro / escuro", "", () =>
			window.PolyStore.toggleTheme(),
		);
		const resetBtn = button("Esquecer última operação", "btn-warn", () => {
			window.PolyStore.clearLastOp();
			resetBtn.textContent = "Última operação esquecida";
		});

		let armed = false;
		const shutdownBtn = button("Encerrar servidor local", "btn-warn", async () => {
			if (!armed) {
				armed = true;
				shutdownBtn.textContent = "Confirmar encerramento";
				setTimeout(() => {
					armed = false;
					shutdownBtn.textContent = "Encerrar servidor local";
				}, 4000);
				return;
			}
			await apiShutdown();
		});

		container.append(
			box(
				"section",
				{ class: "screen" },
				box(
					"header",
					{ class: "screen-head" },
					button("← Menu", "btn-ghost", () => navigate("#menu")),
					el("h1", null, "Opções e Diagnóstico"),
				),
				buildProfileCard(),
				buildAudioCard(),
				box(
					"div",
					{ class: "card" },
					doctorSlot,
					box(
						"div",
						{ class: "actions-row" },
						smokeBtn,
						refreshBtn,
						exportTxtBtn,
						exportJsonBtn,
					),
					smokeSlot,
				),
				buildImportCard(),
				box(
					"div",
					{ class: "card" },
					el("h2", null, "Preferências e sessão"),
					box("div", { class: "actions-row" }, themeBtn, resetBtn, shutdownBtn),
				),
			),
		);
	}

	window.PolyOptions = { render: renderOptions };
})();
