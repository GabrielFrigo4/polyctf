(() => {
	"use strict";

	const { el, box, button, apiGet, apiPost, apiShutdown, copyText } = window.PolyAPI;
	const { navigate } = window.PolyRouter;
	const STATUS_LABELS = { pass: "OK", warn: "AVISO", fail: "FALHA" };

	function tile(label, value, sub, cls) {
		return box(
			"div",
			{ class: `doctor-tile ${cls || ""}`.trim() },
			el("span", { class: "doctor-tile-label" }, label),
			el("strong", { class: "doctor-tile-value" }, value),
			sub ? el("span", { class: "doctor-tile-sub muted" }, sub) : null,
		);
	}

	function buildDoctorPanel(doctor) {
		const isReady = Boolean(doctor.ready);
		const driver = doctor.vm_driver || "desconhecido";
		const accel = doctor.accel || "unavailable";
		const accelOk = accel !== "unavailable";
		const badge = el(
			"span",
			{ class: `pill ${isReady ? "pill-ok" : "pill-warn"}` },
			isReady ? "PRONTO PARA VMs" : "DRIVER / RECURSO PENDENTE",
		);
		const grid = box(
			"div",
			{ class: "doctor-grid" },
			tile("Sistema Hospedeiro", String(doctor.host_os || doctor.platform || "?"), `${doctor.arch || "?"} · Python ${doctor.python || "?"}`, "tile-neutral"),
			tile("Driver de VM (Único)", driver, isReady ? "Instalado e pronto" : "Configuração pendente", isReady ? "tile-ok" : "tile-warn"),
			tile("Aceleração de Hardware", accelOk ? accel : "Indisponível", accelOk ? `CPU: ${doctor.cpu_model || "host"}` : "Sem fallback TCG", accelOk ? "tile-ok" : "tile-warn"),
			tile("Firmware UEFI & Seed ISO", doctor.ovmf_path ? "UEFI OK" : "UEFI Ausente", `ISO: ${doctor.iso_builder || "python-iso9660"}`, doctor.ovmf_path ? "tile-ok" : "tile-neutral"),
		);
		const rtEntries = Object.entries(doctor.runtimes || {});
		const rtRow = el("div", { class: "doctor-runtimes" });
		if (rtEntries.length) {
			rtEntries.forEach(([name, ok]) => {
				rtRow.append(el("span", { class: `pill ${ok ? "pill-ok" : "pill-muted"}` }, `${name}: ${ok ? "OK" : "AUSENTE"}`));
			});
		} else {
			rtRow.append(el("span", { class: "muted" }, "Nenhum runtime de container adicional detectado."));
		}
		const notesList = el("ul", { class: "notes-list" });
		(doctor.notes || []).forEach((n) => notesList.append(el("li", { class: "muted" }, n)));
		return box(
			"div",
			{ class: "doctor-summary-wrap" },
			box("div", { class: "row-between wrap" }, el("h2", null, "Diagnóstico Visual do Computador"), badge),
			grid,
			box("div", { class: "doctor-section" }, el("span", { class: "doctor-tile-label" }, "Runtimes e Ferramentas Detectadas"), rtRow),
			notesList.childElementCount ? notesList : null,
		);
	}

	function renderSmokeResult(slot, data) {
		slot.replaceChildren();
		const summaryCls = data.ok ? "pill pill-ok" : "pill pill-err";
		slot.append(
			box(
				"div",
				{ class: "row-between wrap" },
				el("strong", null, data.summary_pt || "Autoteste concluído."),
				el("span", { class: summaryCls }, `${data.mode || "ok"} · ${data.duration_ms || 0} ms`),
			),
		);
		const list = el("ol", { class: "smoke-list" });
		(data.checks || []).forEach((chk) => {
			const item = box(
				"li",
				{ class: `smoke-item smoke-${chk.status || "warn"}` },
				box(
					"div",
					{ class: "row-between wrap" },
					el("strong", null, chk.label || chk.id),
					el("span", { class: `pill smoke-badge-${chk.status}` }, STATUS_LABELS[chk.status] || chk.status),
				),
				el("p", { class: "muted" }, chk.detail || ""),
			);
			if (chk.fix_pt) {
				const copyBtn = button("Copiar comando", "btn-ghost", async () => {
					copyBtn.textContent = (await copyText(chk.fix_pt)) ? "Copiado" : "Selecione o texto";
				});
				item.append(box("div", { class: "smoke-fix" }, el("code", null, chk.fix_pt), copyBtn));
			}
			list.append(item);
		});
		slot.append(list);
	}

	async function renderOptions(container) {
		const doctor = await apiGet("/api/doctor").catch(() => ({}));
		if (window.PolyApp && window.PolyApp.refreshDoctorPill) window.PolyApp.refreshDoctorPill(doctor);

		const doctorSlot = el("div", { class: "doctor-slot" });
		doctorSlot.replaceChildren(buildDoctorPanel(doctor));
		const smokeSlot = el("div", { class: "smoke-slot" });

		const refreshBtn = button("Atualizar diagnóstico", "", async () => {
			refreshBtn.disabled = true;
			refreshBtn.textContent = "Verificando...";
			const fresh = await apiGet("/api/doctor").catch(() => ({}));
			doctorSlot.replaceChildren(buildDoctorPanel(fresh));
			if (window.PolyApp && window.PolyApp.refreshDoctorPill) window.PolyApp.refreshDoctorPill(fresh);
			refreshBtn.disabled = false;
			refreshBtn.textContent = "Atualizar diagnóstico";
		});

		const smokeBtn = button("Testar ambiente agora", "btn-primary", async () => {
			smokeBtn.disabled = true;
			smokeBtn.textContent = "Testando...";
			const res = await apiPost("/api/doctor/smoke", {});
			smokeBtn.disabled = false;
			smokeBtn.textContent = "Testar ambiente novamente";
			if (res.ok) renderSmokeResult(smokeSlot, res.data);
			else smokeSlot.replaceChildren(el("p", { class: "muted" }, res.data.error || "Erro ao executar autoteste."));
		});

		const themeBtn = button("Alternar tema claro / escuro", "", () => window.PolyStore.toggleTheme());
		const resetBtn = button("Esquecer última operação", "btn-warn", () => {
			window.PolyStore.clearLastOp();
			resetBtn.textContent = "Última operação esquecida";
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

		const srcInput = el("input", { type: "text", class: "input-text", placeholder: "Caminho local da pasta, .polyctf.zip ou .tar.gz" });
		const impSlot = el("div", { class: "smoke-slot", "aria-live": "polite" });
		const impBtn = button("Importar pacote", "btn-primary", async () => {
			const src = (srcInput.value || "").trim();
			if (!src) { impSlot.textContent = "Informe o caminho local do pacote."; return; }
			impBtn.disabled = true;
			impSlot.textContent = "Validando pacote declarativo (sem execução no host)...";
			try {
				const res = await apiPost("/api/packages/import", { source: src });
				if (!res.ok) {
					impSlot.textContent = `Falha na importação: ${(res.data && res.data.error) || `HTTP ${res.status}`}`;
				} else {
					const tid = res.data && res.data.track ? res.data.track.id : "";
					impSlot.textContent = `Pacote importado com sucesso: ${tid}`;
					srcInput.value = "";
					if (window.PolyStore && window.PolyStore.refreshTracks) await window.PolyStore.refreshTracks();
				}
			} catch (err) {
				impSlot.textContent = `Falha na importação: ${err.message || err}`;
			} finally {
				impBtn.disabled = false;
			}
		});

		container.append(
			box(
				"section",
				{ class: "screen" },
				box("header", { class: "screen-head" }, button("← Menu", "btn-ghost", () => navigate("#menu")), el("h1", null, "Opções e Diagnóstico")),
				box("div", { class: "card" }, doctorSlot, box("div", { class: "actions-row" }, smokeBtn, refreshBtn), smokeSlot),
				box(
					"div",
					{ class: "card" },
					el("h2", null, "Importar Trilha ou Desafio"),
					el("p", null, "Importa pacotes declarativos (.polyctf.zip, .tar.* ou pasta) com validação estrita e zero execução de código no host."),
					box("div", { class: "actions-row" }, srcInput, impBtn),
					impSlot,
				),
				box("div", { class: "card" }, el("h2", null, "Preferências e sessão"), box("div", { class: "actions-row" }, themeBtn, resetBtn, shutdownBtn)),
			),
		);
	}

	window.PolyOptions = { render: renderOptions };
})();
