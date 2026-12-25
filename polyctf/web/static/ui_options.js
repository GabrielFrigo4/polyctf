(() => {
	"use strict";

	const { el, box, button, apiGet, apiPost, apiShutdown, copyText } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	const STATUS_LABELS = { pass: "OK", warn: "AVISO", fail: "FALHA" };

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
					const ok = await copyText(chk.fix_pt);
					copyBtn.textContent = ok ? "Copiado" : "Selecione o texto";
				});
				item.append(
					box(
						"div",
						{ class: "smoke-fix" },
						el("code", null, chk.fix_pt),
						copyBtn,
					),
				);
			}
			list.append(item);
		});
		slot.append(list);
	}

	async function renderOptions(container) {
		const doctor = await apiGet("/api/doctor").catch(() => ({}));
		const hostLine = `Sistema hospedeiro: ${doctor.host_os || "?"} (${doctor.arch || "?"}) · Aceleração: ${doctor.accel || "?"} · Estado: ${doctor.ready ? "Pronto para máquinas virtuais" : "Modo simulação (sem QEMU no PATH)"}`;

		const notesList = el("ul", { class: "notes-list" });
		(doctor.notes || []).forEach((n) => notesList.append(el("li", { class: "muted" }, n)));

		const smokeSlot = el("div", { class: "smoke-slot" });
		const smokeBtn = button("Testar ambiente agora", "btn-primary", async () => {
			smokeBtn.disabled = true;
			smokeBtn.textContent = "Testando...";
			const res = await apiPost("/api/doctor/smoke", {});
			smokeBtn.disabled = false;
			smokeBtn.textContent = "Testar ambiente novamente";
			if (res.ok) renderSmokeResult(smokeSlot, res.data);
			else smokeSlot.replaceChildren(el("p", { class: "muted" }, res.data.error || "Erro ao executar autoteste."));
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
				box(
					"div",
					{ class: "card" },
					el("h2", null, "Diagnóstico do computador"),
					el("p", null, hostLine),
					notesList.childElementCount ? notesList : null,
					box("div", { class: "actions-row" }, smokeBtn),
					smokeSlot,
				),
				(() => {
					const srcInput = el("input", {
						type: "text",
						class: "input-text",
						placeholder: "Caminho local da pasta, .polyctf.zip ou .tar.gz",
					});
					const impSlot = el("div", { class: "smoke-slot", "aria-live": "polite" });
					const impBtn = button("Importar pacote", "btn-primary", async () => {
						const src = (srcInput.value || "").trim();
						if (!src) { impSlot.textContent = "Informe o caminho local do pacote."; return; }
						impBtn.disabled = true;
						impSlot.textContent = "Validando pacote declarativo (sem execução no host)...";
						try {
							const res = await apiPost("/api/packages/import", { source: src });
							const tid = res && res.track ? res.track.id : "";
							impSlot.textContent = `Pacote importado com sucesso: ${tid}`;
							srcInput.value = "";
							if (window.PolyStore && window.PolyStore.refreshTracks) {
								await window.PolyStore.refreshTracks();
							}
						} catch (err) {
							impSlot.textContent = `Falha na importação: ${err.message || err}`;
						} finally {
							impBtn.disabled = false;
						}
					});
					return box(
						"div",
						{ class: "card" },
						el("h2", null, "Importar Trilha ou Desafio"),
						el("p", null, "Importa pacotes declarativos (.polyctf.zip, .tar.* ou pasta) com validação estrita e zero execução de código no host."),
						box("div", { class: "actions-row" }, srcInput, impBtn),
						impSlot,
					);
				})(),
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
