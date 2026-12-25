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
			tile(
				"Sistema Hospedeiro",
				String(doctor.host_os || doctor.platform || "?"),
				`${doctor.arch || "?"} · Python ${doctor.python || "?"}`,
				"tile-neutral",
			),
			tile(
				"Driver de VM (Único)",
				driver,
				isReady ? "Instalado e pronto" : "Configuração pendente",
				isReady ? "tile-ok" : "tile-warn",
			),
			tile(
				"Aceleração de Hardware",
				accelOk ? accel : "Indisponível",
				accelOk ? `CPU: ${doctor.cpu_model || "host"}` : "Sem fallback TCG",
				accelOk ? "tile-ok" : "tile-warn",
			),
			tile(
				"Firmware UEFI & Seed ISO",
				doctor.ovmf_path ? "UEFI OK" : "UEFI Ausente",
				`ISO: ${doctor.iso_builder || "python-iso9660"}`,
				doctor.ovmf_path ? "tile-ok" : "tile-neutral",
			),
		);
		const rtEntries = Object.entries(doctor.runtimes || {});
		const rtRow = el("div", { class: "doctor-runtimes" });
		if (rtEntries.length) {
			rtEntries.forEach(([name, ok]) => {
				rtRow.append(
					el(
						"span",
						{ class: `pill ${ok ? "pill-ok" : "pill-muted"}` },
						`${name}: ${ok ? "OK" : "AUSENTE"}`,
					),
				);
			});
		} else {
			rtRow.append(
				el(
					"span",
					{ class: "muted" },
					"Nenhum runtime de container adicional detectado.",
				),
			);
		}
		const notesList = el("ul", { class: "notes-list" });
		(doctor.notes || []).forEach((n) => notesList.append(el("li", { class: "muted" }, n)));
		return box(
			"div",
			{ class: "doctor-summary-wrap" },
			box(
				"div",
				{ class: "row-between wrap" },
				el("h2", null, "Diagnóstico Visual do Computador"),
				badge,
			),
			grid,
			box(
				"div",
				{ class: "doctor-section" },
				el("span", { class: "doctor-tile-label" }, "Runtimes e Ferramentas Detectadas"),
				rtRow,
			),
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
				el(
					"span",
					{ class: summaryCls },
					`${data.mode || "ok"} · ${data.duration_ms || 0} ms`,
				),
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
					el(
						"span",
						{ class: `pill smoke-badge-${chk.status}` },
						STATUS_LABELS[chk.status] || chk.status,
					),
				),
				el("p", { class: "muted" }, chk.detail || ""),
			);
			if (chk.fix_pt) {
				const copyBtn = button("Copiar comando", "btn-ghost", async () => {
					copyBtn.textContent = (await copyText(chk.fix_pt))
						? "Copiado"
						: "Selecione o texto";
				});
				item.append(
					box("div", { class: "smoke-fix" }, el("code", null, chk.fix_pt), copyBtn),
				);
			}
			list.append(item);
		});
		slot.append(list);
	}

	function buildDiagnosticPayload(doctor, smoke) {
		const snap = window.PolyStore && window.PolyStore.get ? window.PolyStore.get() : {};
		const doc = doctor || {};
		return {
			versao:
				doc.version ||
				doc.polyctf_version ||
				(snap.runtime && snap.runtime.version) ||
				"desconhecida",
			timestamp_utc: new Date().toISOString(),
			so_hospedeiro: doc.host_os || doc.platform || "desconhecido",
			arquitetura: doc.arch || "desconhecida",
			python: doc.python || "desconhecido",
			driver_vm: doc.vm_driver || "desconhecido",
			aceleracao: doc.accel || "unavailable",
			cpu: doc.cpu_model || "desconhecida",
			uefi_path: doc.ovmf_path || null,
			iso_builder: doc.iso_builder || "python-iso9660",
			pronto_para_vms: Boolean(doc.ready),
			runtimes_detectados: doc.runtimes || {},
			notas: Array.isArray(doc.notes) ? doc.notes : [],
			ultimo_autoteste: smoke || null,
		};
	}

	function formatDiagnosticText(payload) {
		const lines = [
			"=== PolyCTF — Relatório de Diagnóstico do Ambiente ===",
			`Versão: ${payload.versao}`,
			`Timestamp (UTC): ${payload.timestamp_utc}`,
			`SO Hospedeiro: ${payload.so_hospedeiro}`,
			`Arquitetura: ${payload.arquitetura}`,
			`Python: ${payload.python}`,
			`Driver de VM: ${payload.driver_vm}`,
			`Aceleração de Hardware: ${payload.aceleracao}`,
			`CPU: ${payload.cpu}`,
			`Firmware UEFI: ${payload.uefi_path ? payload.uefi_path : "Ausente"}`,
			`Gerador ISO: ${payload.iso_builder}`,
			`Pronto para VMs: ${payload.pronto_para_vms ? "SIM" : "NÃO"}`,
			"",
			"Runtimes e Ferramentas Detectadas:",
		];
		const rtEntries = Object.entries(payload.runtimes_detectados || {});
		if (rtEntries.length) {
			rtEntries.forEach(([name, ok]) =>
				lines.push(`  - ${name}: ${ok ? "OK" : "AUSENTE"}`),
			);
		} else {
			lines.push("  (nenhum runtime adicional detectado)");
		}
		lines.push("", "Notas:");
		if (payload.notas && payload.notas.length) {
			payload.notas.forEach((n) => lines.push(`  - ${n}`));
		} else {
			lines.push("  (sem notas)");
		}
		lines.push("", "Último Autoteste:");
		if (payload.ultimo_autoteste) {
			const sm = payload.ultimo_autoteste;
			lines.push(`  Resumo: ${sm.summary_pt || "Autoteste concluído."}`);
			lines.push(
				`  Status geral: ${sm.ok ? "OK" : "FALHA"} (${sm.mode || "ok"} · ${sm.duration_ms || 0} ms)`,
			);
			(sm.checks || []).forEach((chk) => {
				lines.push(
					`  - [${STATUS_LABELS[chk.status] || chk.status || "?"}] ${chk.label || chk.id}: ${chk.detail || ""}`,
				);
				if (chk.fix_pt) lines.push(`      Correção sugerida: ${chk.fix_pt}`);
			});
		} else {
			lines.push("  (não executado nesta sessão)");
		}
		return `${lines.join("\n")}\n`;
	}

	function downloadBlob(filename, content, mimeType) {
		const blob = new Blob([content], { type: mimeType });
		const url = URL.createObjectURL(blob);
		const a = el("a", { href: url, download: filename });
		document.body.appendChild(a);
		a.click();
		a.remove();
		setTimeout(() => URL.revokeObjectURL(url), 1000);
	}

	function arrayBufferToBase64(buffer) {
		const bytes = new Uint8Array(buffer);
		const chunkSize = 0x8000;
		const chunks = [];
		for (let i = 0; i < bytes.length; i += chunkSize) {
			const sub = bytes.subarray(i, i + chunkSize);
			chunks.push(String.fromCharCode.apply(null, sub));
		}
		return btoa(chunks.join(""));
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

		const doctorHint = el(
			"p",
			{ class: "doctor-actions-hint" },
			'O botão "Re-executar diagnóstico (polyctf doctor)" executa o polyctf doctor em tempo real no host para atualizar o status do hipervisor, aceleração de hardware e ferramentas.',
		);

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

		const impSlot = el("div", { class: "smoke-slot", "aria-live": "polite" });
		const fileInput = el("input", {
			type: "file",
			accept: ".zip,.tar,.gz,.tgz",
			hidden: "",
		});
		const dirInput = el("input", {
			type: "file",
			webkitdirectory: "",
			multiple: "",
			hidden: "",
		});

		const handleUploadSuccess = async (res, fallbackLabel) => {
			if (!res.ok) {
				impSlot.textContent = `Falha na importação: ${(res.data && res.data.error) || `HTTP ${res.status}`}`;
				return;
			}
			const tid = res.data && res.data.track ? res.data.track.id : fallbackLabel;
			impSlot.textContent = `Pacote importado com sucesso: ${tid}`;
			if (window.PolyStore && window.PolyStore.refreshTracks)
				await window.PolyStore.refreshTracks();
		};

		const pickFileBtn = button("Selecionar arquivo (.zip / .tar.gz)", "btn-primary", () =>
			fileInput.click(),
		);
		const pickDirBtn = button("Selecionar pasta do pacote", "", () => dirInput.click());

		fileInput.addEventListener("change", async () => {
			const file = fileInput.files && fileInput.files[0];
			if (!file) return;
			pickFileBtn.disabled = true;
			pickDirBtn.disabled = true;
			impSlot.textContent = `Lendo e enviando ${file.name} (validação declarativa sem execução no host)...`;
			try {
				const buf = await file.arrayBuffer();
				const res = await apiPost("/api/packages/upload", {
					filename: file.name,
					content_base64: arrayBufferToBase64(buf),
				});
				await handleUploadSuccess(res, file.name);
			} catch (err) {
				impSlot.textContent = `Falha na importação: ${err.message || err}`;
			} finally {
				fileInput.value = "";
				pickFileBtn.disabled = false;
				pickDirBtn.disabled = false;
			}
		});

		dirInput.addEventListener("change", async () => {
			const fileList = Array.from(dirInput.files || []);
			if (!fileList.length) return;
			pickFileBtn.disabled = true;
			pickDirBtn.disabled = true;
			impSlot.textContent = `Lendo ${fileList.length} arquivo(s) da pasta (validação declarativa sem execução no host)...`;
			try {
				const files = [];
				for (const f of fileList) {
					const buf = await f.arrayBuffer();
					files.push({
						path: f.webkitRelativePath || f.name,
						content_base64: arrayBufferToBase64(buf),
					});
				}
				const res = await apiPost("/api/packages/upload", { files });
				await handleUploadSuccess(res, `${fileList.length} arquivo(s)`);
			} catch (err) {
				impSlot.textContent = `Falha na importação: ${err.message || err}`;
			} finally {
				dirInput.value = "";
				pickFileBtn.disabled = false;
				pickDirBtn.disabled = false;
			}
		});

		const srcInput = el("input", {
			type: "text",
			class: "input-text",
			placeholder: "Caminho local da pasta, .polyctf.zip ou .tar.gz",
		});
		const impBtn = button("Importar por caminho", "btn-ghost", async () => {
			const src = (srcInput.value || "").trim();
			if (!src) {
				impSlot.textContent = "Informe o caminho local do pacote.";
				return;
			}
			impBtn.disabled = true;
			impSlot.textContent = "Validando pacote declarativo (sem execução no host)...";
			try {
				const res = await apiPost("/api/packages/import", { source: src });
				await handleUploadSuccess(res, src);
				if (res.ok) srcInput.value = "";
			} catch (err) {
				impSlot.textContent = `Falha na importação: ${err.message || err}`;
			} finally {
				impBtn.disabled = false;
			}
		});

		const manualDetails = el("details", { class: "import-manual" }, [
			el("summary", null, "Ou informar caminho local manualmente"),
			box("div", { class: "actions-row" }, srcInput, impBtn),
		]);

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
					doctorSlot,
					box(
						"div",
						{ class: "actions-row" },
						smokeBtn,
						refreshBtn,
						exportTxtBtn,
						exportJsonBtn,
					),
					doctorHint,
					smokeSlot,
				),
				box(
					"div",
					{ class: "card" },
					el("h2", null, "Importar Trilha ou Desafio"),
					el(
						"p",
						null,
						"Importa pacotes declarativos (.polyctf.zip, .tar.* ou pasta) com validação estrita e zero execução de código no host.",
					),
					box(
						"div",
						{ class: "import-picker-row" },
						pickFileBtn,
						pickDirBtn,
						fileInput,
						dirInput,
					),
					manualDetails,
					impSlot,
				),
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
