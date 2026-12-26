(() => {
	"use strict";

	const { el, box, button, copyText } = window.PolyAPI;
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
		const cpuInfo = doctor.cpu_model || "host";
		const isaList = Array.isArray(doctor.isa_flags)
			? doctor.isa_flags.join(", ")
			: doctor.arch || "?";
		const grid = box(
			"div",
			{ class: "doctor-grid" },
			tile("Sistema Hospedeiro", String(doctor.host_os || doctor.platform || "?"), `${doctor.arch || "?"} · Python ${doctor.python || "?"}`, "tile-neutral"),
			tile("Driver de VM (Único)", driver, isReady ? "Instalado e pronto" : "Configuração pendente", isReady ? "tile-ok" : "tile-warn"),
			tile("Aceleração & CPU ISA", accelOk ? accel : "Indisponível", accelOk ? `${cpuInfo} · ISA: ${isaList}` : `Sem fallback TCG · ISA: ${isaList}`, accelOk ? "tile-ok" : "tile-warn"),
			tile("Firmware UEFI & Seed ISO", doctor.ovmf_path ? "UEFI OK" : "UEFI Ausente", `ISO: ${doctor.iso_builder || "python-iso9660"}`, doctor.ovmf_path ? "tile-ok" : "tile-neutral"),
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
		const isaWarn =
			doctor.isa_warning &&
			el("p", { class: "notice", role: "note" }, String(doctor.isa_warning));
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
			isaWarn || null,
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

	window.PolyOptionsDoctor = {
		buildDoctorPanel,
		renderSmokeResult,
		buildDiagnosticPayload,
		formatDiagnosticText,
		downloadBlob,
	};
})();
