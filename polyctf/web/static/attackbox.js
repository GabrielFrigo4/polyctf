(() => {
	"use strict";

	const { el, box, button, showError, apiGet, apiPost, copyText } = window.PolyAPI;

	const DEFAULT_OSES = [
		"debian",
		"devuan",
		"rocky",
		"alpine",
		"freebsd",
		"openbsd",
		"netbsd",
		"omnios",
	];
	const FREEBSD_CONTAINER_OSES = [
		"freebsd",
		"devuan",
		"alpine",
		"artix",
		"chimera",
		"gentoo",
		"void",
	];
	const NON_LINUX_OSES = new Set([
		"freebsd",
		"openbsd",
		"netbsd",
		"omnios",
		"illumos",
		"windows",
	]);

	let lastAttackBox = null;
	let allOsOptions = DEFAULT_OSES.slice();
	let hostOs = "";
	let abPollTimer = null;
	const AB_BUSY = new Set(["downloading", "starting", "provisioning", "stopping", "pending"]);

	function allowedOsList(mode) {
		const normalizedHost = String(hostOs || "").toLowerCase();
		if (mode === "container" && normalizedHost === "freebsd") {
			const matched = FREEBSD_CONTAINER_OSES.filter((id) => allOsOptions.includes(id));
			return matched.length ? matched : FREEBSD_CONTAINER_OSES.slice();
		}
		if (mode === "container" && normalizedHost === "linux") {
			const matched = allOsOptions.filter((id) => !NON_LINUX_OSES.has(String(id).toLowerCase()));
			return matched.length ? matched : allOsOptions.slice();
		}
		return allOsOptions.slice();
	}

	function fillOsSelect(selectEl, mode) {
		if (!selectEl) return;
		const prev = selectEl.value;
		const list = allowedOsList(mode);
		selectEl.replaceChildren(
			...list.map((id) => el("option", { value: id }, id)),
		);
		if (list.includes(prev)) selectEl.value = prev;
	}

	function renderAttackBoxStatus(payload) {
		lastAttackBox = payload && payload.instance ? payload.instance : payload;
		const pill = document.getElementById("ab-status-pill");
		const details = document.getElementById("ab-details");
		const upBtn = document.getElementById("ab-up-btn");
		const downBtn = document.getElementById("ab-down-btn");
		if (!pill || !details) return;
		if (abPollTimer) { clearTimeout(abPollTimer); abPollTimer = null; }
		const st = String((lastAttackBox && lastAttackBox.status) || "stopped").toLowerCase();
		if (!lastAttackBox || !lastAttackBox.status || st === "stopped") {
			pill.textContent = "Parada";
			pill.className = "pill";
			details.className = "vm-details is-empty muted";
			details.textContent = "Nenhuma AttackBox ativa.";
			if (upBtn) { upBtn.disabled = false; upBtn.textContent = "Subir"; }
			if (downBtn) { downBtn.disabled = true; downBtn.textContent = "Parar"; }
			return;
		}
		details.className = "vm-details muted";
		pill.textContent = `${lastAttackBox.status} · ${lastAttackBox.runtime || "qemu"}`;
		pill.className = st === "running" ? "pill pill-ok" : "pill pill-warn";
		if (upBtn) { upBtn.disabled = st === "running" || AB_BUSY.has(st); upBtn.textContent = AB_BUSY.has(st) ? "Subindo..." : "Subir"; }
		if (downBtn) { downBtn.disabled = AB_BUSY.has(st); downBtn.textContent = st === "stopping" ? "Parando..." : "Parar"; }
		if (AB_BUSY.has(st) && pill.isConnected) {
			abPollTimer = setTimeout(() => { if (pill.isConnected) refreshAttackBox().catch(() => null); }, 2500);
		}
		const lines = [
			`SO: ${lastAttackBox.os_id} | Runtime: ${lastAttackBox.runtime || "qemu"}`,
			`Status: ${lastAttackBox.status}`,
		];
		if (lastAttackBox.ssh_command) lines.push(`SSH: ${lastAttackBox.ssh_command}`);
		if (lastAttackBox.console_command) lines.push(`Console: ${lastAttackBox.console_command}`);
		details.textContent = lines.join("\n");
	}

	async function refreshAttackBox() {
		try {
			const status = await apiGet("/api/attackbox/status");
			renderAttackBoxStatus(status);
		} catch (err) {
			showError(err.message);
		}
	}

	function initAttackBox(osOptions, detectedHostOs) {
		allOsOptions = Array.isArray(osOptions) && osOptions.length
			? [...new Set(osOptions)]
			: DEFAULT_OSES.slice();
		hostOs = String(detectedHostOs || "").toLowerCase();
	}

	function buildCard() {
		const pill = el("span", { id: "ab-status-pill", class: "pill", role: "status" }, "Parada");
		const osSelect = el("select", {
			id: "ab-os-select",
			class: "select select-compact",
			"aria-label": "Sistema operacional da AttackBox",
		});
		const modeSelect = box("select", {
			id: "ab-mode-select",
			class: "select select-compact",
			"aria-label": "Modo da AttackBox",
		}, el("option", { value: "vm" }, "VM"), el("option", { value: "container" }, "Container"));
		const details = el("pre", { id: "ab-details", class: "vm-details is-empty muted" }, "Nenhuma AttackBox ativa.");
		const upBtn = button("Subir", "btn-primary", async () => {
			showError("");
			upBtn.disabled = true;
			upBtn.textContent = "Subindo...";
			pill.textContent = "starting...";
			pill.className = "pill pill-warn";
			const res = await apiPost("/api/attackbox/up", {
				os_id: osSelect.value,
				mode: modeSelect.value,
				dry_run: false,
				allow_system_containers: modeSelect.value === "container",
			});
			if (!res.ok) {
				showError(`AttackBox erro: ${res.data.error || res.status}`);
				await refreshAttackBox();
				return;
			}
			renderAttackBoxStatus(res.data);
		}, { id: "ab-up-btn" });
		const downBtn = button("Parar", "", async () => {
			showError("");
			downBtn.disabled = true;
			downBtn.textContent = "Parando...";
			const res = await apiPost("/api/attackbox/down", {});
			if (!res.ok) {
				showError(`AttackBox erro: ${res.data.error || res.status}`);
				await refreshAttackBox();
				return;
			}
			renderAttackBoxStatus({ status: "stopped" });
		}, { id: "ab-down-btn" });
		const copyBtn = button("Copiar SSH", "", async () => {
			const cmd = lastAttackBox && lastAttackBox.ssh_command;
			const ok = await copyText(cmd || "");
			copyBtn.textContent = ok ? "Copiado!" : "Sem SSH";
			setTimeout(() => {
				copyBtn.textContent = "Copiar SSH";
			}, 1500);
		});
		modeSelect.addEventListener("change", () => fillOsSelect(osSelect, modeSelect.value));
		fillOsSelect(osSelect, modeSelect.value);
		const selectors = box("div", { class: "ab-selectors" }, osSelect, modeSelect);
		const actions = box("div", { class: "ab-actions" }, upBtn, downBtn, copyBtn);
		const head = box("div", { class: "row-between" }, el("h2", null, "AttackBox"), pill);
		const card = box("section", { id: "attackbox-panel", class: "card op-attackbox-card" }, head, selectors, actions, details);
		refreshAttackBox().catch(() => null);
		return card;
	}

	function setToggleVisible() {}

	window.PolyAttackBox = {
		setToggleVisible,
		initAttackBox,
		buildCard,
		renderAttackBoxStatus,
		refreshAttackBox,
	};
})();
