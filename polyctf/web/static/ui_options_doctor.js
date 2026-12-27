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

	const OTHER_HOST_LABELS = {
		"qemu-kvm": "Linux · qemu-kvm", kvm: "Linux · kvm", incus: "Linux · incus",
		"qemu-whpx": "Windows · qemu-whpx", whpx: "Windows · whpx", hyperv: "Windows · hyperv", wsl: "Windows · wsl", wslc: "Windows · wslc",
		"qemu-hvf": "macOS · qemu-hvf", hvf: "macOS · hvf", vfkit: "macOS · vfkit",
		"qemu-nvmm": "NetBSD · qemu-nvmm", nvmm: "NetBSD · nvmm",
		vmm: "OpenBSD · vmm", vmctl: "OpenBSD · vmctl", bhyve: "FreeBSD / illumos · bhyve", bastille: "FreeBSD · bastille", jail: "FreeBSD · jail", linuxulator: "FreeBSD · linuxulator", ocijail: "FreeBSD · ocijail", dockerbox: "FreeBSD · dockerbox",
		zoneadm: "illumos · zoneadm", zadm: "illumos · zadm", lx: "illumos · lx",
		podman: "Multi-OS · podman", docker: "Multi-OS · docker",
	};
	const MULTI_OS_RUNTIMES = new Set(["podman", "docker"]);

	const HEALTH_META = { ok: ["pill-ok", "OK"], unsupported_isa: ["pill-warn", "ISA"], error: ["pill-err", "ERRO"] };
	const OS_FAMILY_ROWS = [
		["Windows", ["windows"]],
		["Linux", ["ubuntu", "debian", "kali", "alpine", "rocky", "almalinux", "fedora", "arch", "oraclelinux", "amazonlinux", "azurelinux", "gentoo", "void", "devuan", "artix", "chimera", "flatcar", "talos"]],
		["BSD", ["freebsd", "openbsd", "netbsd"]],
		["illumos", ["omnios"]],
	];

	function formatCpuIsa(cpuIsa, fallbackArch) {
		if (!cpuIsa) return fallbackArch || "?";
		if (typeof cpuIsa === "string") return cpuIsa;
		if (Array.isArray(cpuIsa)) return cpuIsa.join(", ");
		if (typeof cpuIsa === "object") {
			if (cpuIsa.isa_level || cpuIsa.level) return String(cpuIsa.isa_level || cpuIsa.level);
			if (Array.isArray(cpuIsa.flags) && cpuIsa.flags.length) return cpuIsa.flags.slice(0, 6).join(", ");
			try { return JSON.stringify(cpuIsa); } catch (_) { return fallbackArch || "?"; }
		}
		return String(cpuIsa);
	}

	function buildOsHealthSection(osHealth) {
		const map = osHealth || {};
		const total = Object.keys(map).length;
		if (!total) return null;
		const wrap = el("div", { class: "doctor-os-families" });
		const seen = new Set();
		const renderRow = (label, ids) => {
			const present = ids.filter((id) => Object.prototype.hasOwnProperty.call(map, id));
			if (!present.length) return;
			const row = el("div", { class: "doctor-runtimes" });
			present.forEach((osId) => {
				seen.add(osId);
				const info = map[osId];
				const [cls, text] = HEALTH_META[(info && info.status) || "ok"] || HEALTH_META.ok;
				const tip = [info && info.min_isa ? `min: ${info.min_isa}` : "", info && info.reason, info && info.detail].filter(Boolean).join(" · ");
				row.append(el("span", { class: `pill ${cls}`, title: tip || `${osId}: ${text}` }, `${osId}: ${text}`));
			});
			wrap.append(box("div", { class: "doctor-family-row" }, el("span", { class: "doctor-tile-sub muted" }, `${label}: `), row));
		};
		OS_FAMILY_ROWS.forEach(([label, ids]) => renderRow(label, ids));
		const rest = Object.keys(map).filter((id) => !seen.has(id));
		if (rest.length) renderRow("Outros", rest);
		return box("div", { class: "doctor-section" }, el("span", { class: "doctor-tile-label" }, `Saúde dos ${total} Sistemas de Primeira Classe`), wrap);
	}

	const HOST_CLASS_META = {
		windows: ["pill-ok", "Host Classe 1 (Hardware: Windows, Linux, FreeBSD)"],
		linux: ["pill-ok", "Host Classe 1 (Hardware: Windows, Linux, FreeBSD)"],
		freebsd: ["pill-ok", "Host Classe 1 (Hardware: Windows, Linux, FreeBSD)"],
		darwin: ["pill-muted", "Host Classe 2 (Uso em VM: macOS, OpenBSD, NetBSD, illumos)"],
		macos: ["pill-muted", "Host Classe 2 (Uso em VM: macOS, OpenBSD, NetBSD, illumos)"],
		openbsd: ["pill-muted", "Host Classe 2 (Uso em VM: macOS, OpenBSD, NetBSD, illumos)"],
		netbsd: ["pill-muted", "Host Classe 2 (Uso em VM: macOS, OpenBSD, NetBSD, illumos)"],
		illumos: ["pill-muted", "Host Classe 2 (Uso em VM: macOS, OpenBSD, NetBSD, illumos)"],
	};

	function buildDoctorPanel(doctor) {
		const isReady = Boolean(doctor.ready);
		const driver = doctor.vm_driver || "desconhecido";
		const accel = doctor.accel || "unavailable";
		const accelOk = accel !== "unavailable";
		const badge = el("span", { class: `pill ${isReady ? "pill-ok" : "pill-warn"}` }, isReady ? "PRONTO PARA VMs" : "DRIVER / RECURSO PENDENTE");
		const hostOs = String(doctor.host_os || doctor.platform || "host");
		const hostKey = hostOs.toLowerCase();
		const [tierCls, tierLabel] = HOST_CLASS_META[hostKey] || ["pill-muted", "Classe de host não classificada"];
		const tierBadge = el("span", { class: `pill ${tierCls}` }, tierLabel);
		const isaLevel = formatCpuIsa(doctor.cpu_isa || doctor.isa_flags, doctor.arch);
		const grid = box(
			"div",
			{ class: "doctor-grid" },
			tile("Sistema Hospedeiro", hostOs, `${tierLabel} · ${doctor.arch || "?"} · Python ${doctor.python || "?"}`, "tile-neutral"),
			tile("Driver de VM (Único)", driver, isReady ? "Instalado e pronto" : "Configuração pendente", isReady ? "tile-ok" : "tile-warn"),
			tile("Aceleração e CPU ISA", accelOk ? accel : "Indisponível", `${doctor.cpu_model || "host"} · ISA: ${isaLevel}`, accelOk ? "tile-ok" : "tile-warn"),
			tile("Firmware UEFI e Seed ISO", doctor.ovmf_path ? "UEFI OK" : "UEFI Ausente", `ISO: ${doctor.iso_builder || "python-iso9660"}`, doctor.ovmf_path ? "tile-ok" : "tile-neutral"),
		);
		const hostEntries = [];
		const multiMap = new Map();
		const otherEntries = [];
		const pushMulti = (name, ok) => {
			const key = String(name).toLowerCase();
			multiMap.set(key, [name, Boolean(ok || (multiMap.get(key) && multiMap.get(key)[1]))]);
		};
		Object.entries(doctor.runtimes || {}).forEach(([name, ok]) => {
			if (MULTI_OS_RUNTIMES.has(String(name).toLowerCase())) pushMulti(name, ok);
			else hostEntries.push([name, ok]);
		});
		Object.entries(doctor.other_host_runtimes || {}).forEach(([name, ok]) => {
			if (MULTI_OS_RUNTIMES.has(String(name).toLowerCase())) pushMulti(name, ok);
			else otherEntries.push([name, ok]);
		});
		const rtRow = el("div", { class: "doctor-runtimes" });
		if (hostEntries.length) {
			hostEntries.forEach(([name, ok]) => rtRow.append(el("span", { class: `pill ${ok ? "pill-ok" : "pill-muted"}` }, `${name}: ${ok ? "OK" : "AUSENTE"}`)));
		} else {
			rtRow.append(el("span", { class: "muted" }, "Nenhum runtime adicional detectado."));
		}
		const multiEntries = Array.from(multiMap.values());
		const multiSection = multiEntries.length
			? box("div", { class: "doctor-section" }, el("span", { class: "doctor-tile-label" }, "Runtimes Multi-OS"), box("div", { class: "doctor-runtimes" }, ...multiEntries.map(([name, ok]) => el("span", { class: `pill ${ok ? "pill-ok" : "pill-muted"}` }, `Multi-OS · ${name}: ${ok ? "OK" : "AUSENTE"}`))))
			: null;
		const otherDetails = otherEntries.length
			? el("details", { class: "doctor-other-runtimes" }, [
					el("summary", null, `Mostrar demais hosts (${otherEntries.length})`),
					box("div", { class: "doctor-runtimes" }, ...otherEntries.map(([name, ok]) => el("span", { class: `pill ${ok ? "pill-ok" : "pill-muted"}` }, `${OTHER_HOST_LABELS[name] || name}: ${ok ? "OK" : "N/A (outro SO)"}`))),
				])
			: null;
		const notesList = el("ul", { class: "notes-list" });
		(doctor.notes || []).forEach((n) => notesList.append(el("li", { class: "muted" }, n)));
		const isaWarn = doctor.isa_warning && el("p", { class: "notice", role: "note" }, String(doctor.isa_warning));
		return box(
			"div",
			{ class: "doctor-summary-wrap" },
			box("div", { class: "row-between wrap" }, el("h2", null, "Diagnóstico Visual do Computador"), box("div", { class: "doctor-runtimes" }, tierBadge, badge)),
			grid,
			isaWarn || null,
			box("div", { class: "doctor-section" }, el("span", { class: "doctor-tile-label" }, `Runtimes e ferramentas do ${hostOs}`), rtRow),
			multiSection,
			otherDetails ? box("div", { class: "doctor-section" }, otherDetails) : null,
			buildOsHealthSection(doctor.os_health),
			notesList.childElementCount ? notesList : null,
		);
	}

	function renderSmokeResult(slot, data) {
		slot.replaceChildren();
		slot.append(box("div", { class: "row-between wrap" }, el("strong", null, data.summary_pt || "Autoteste concluído."), el("span", { class: data.ok ? "pill pill-ok" : "pill pill-err" }, `${data.mode || "ok"} · ${data.duration_ms || 0} ms`)));
		const list = el("ol", { class: "smoke-list" });
		(data.checks || []).forEach((chk) => {
			const item = box("li", { class: `smoke-item smoke-${chk.status || "warn"}` }, box("div", { class: "row-between wrap" }, el("strong", null, chk.label || chk.id), el("span", { class: `pill smoke-badge-${chk.status}` }, STATUS_LABELS[chk.status] || chk.status)), el("p", { class: "muted" }, chk.detail || ""));
			if (chk.fix_pt) {
				const copyBtn = button("Copiar comando", "btn-ghost", async () => { copyBtn.textContent = (await copyText(chk.fix_pt)) ? "Copiado" : "Selecione o texto"; });
				item.append(box("div", { class: "smoke-fix" }, el("code", null, chk.fix_pt), copyBtn));
			}
			list.append(item);
		});
		slot.append(list);
	}

	function buildDiagnosticPayload(doctor, smoke) {
		const snap = window.PolyStore && window.PolyStore.get ? window.PolyStore.get() : {};
		const doc = doctor || {};
		return {
			versao: doc.version || doc.polyctf_version || (snap.runtime && snap.runtime.version) || "desconhecida",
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
			"=== PolyCTF - Relatório de Diagnóstico do Ambiente ===",
			`Versão: ${payload.versao}`, `Timestamp (UTC): ${payload.timestamp_utc}`, `SO Hospedeiro: ${payload.so_hospedeiro}`,
			`Arquitetura: ${payload.arquitetura}`, `Python: ${payload.python}`, `Driver de VM: ${payload.vm_driver}`,
			`Aceleração de Hardware: ${payload.aceleracao}`, `CPU: ${payload.cpu}`, `Firmware UEFI: ${payload.uefi_path || "Ausente"}`,
			`Gerador ISO: ${payload.iso_builder}`, `Pronto para VMs: ${payload.pronto_para_vms ? "SIM" : "NÃO"}`,
			"", "Runtimes e Ferramentas Detectadas:",
		];
		const rtEntries = Object.entries(payload.runtimes_detectados || {});
		if (rtEntries.length) rtEntries.forEach(([name, ok]) => lines.push(`  - ${name}: ${ok ? "OK" : "AUSENTE"}`));
		else lines.push("  (nenhum runtime adicional detectado)");
		lines.push("", "Notas:");
		if (payload.notas && payload.notas.length) payload.notas.forEach((n) => lines.push(`  - ${n}`));
		else lines.push("  (sem notas)");
		lines.push("", "Último Autoteste:");
		if (payload.ultimo_autoteste) {
			const sm = payload.ultimo_autoteste;
			lines.push(`  Resumo: ${sm.summary_pt || "Autoteste concluído."}`);
			lines.push(`  Status geral: ${sm.ok ? "OK" : "FALHA"} (${sm.mode || "ok"} · ${sm.duration_ms || 0} ms)`);
			(sm.checks || []).forEach((chk) => {
				lines.push(`  - [${STATUS_LABELS[chk.status] || chk.status || "?"}] ${chk.label || chk.id}: ${chk.detail || ""}`);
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

	window.PolyOptionsDoctor = { buildDoctorPanel, renderSmokeResult, buildDiagnosticPayload, formatDiagnosticText, downloadBlob };
})();
