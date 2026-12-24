(() => {
	"use strict";

	const { el, showError, apiGet, apiPost, copyText } = window.PolyAPI;

	let lastAttackBox = null;

	function renderAttackBoxStatus(payload) {
		lastAttackBox = payload && payload.instance ? payload.instance : payload;
		const pill = document.getElementById("ab-status-pill");
		const details = document.getElementById("ab-details");
		if (!pill || !details) return;
		if (!lastAttackBox || !lastAttackBox.status || lastAttackBox.status === "stopped") {
			pill.textContent = "Parada";
			pill.className = "pill";
			details.textContent = "Nenhuma AttackBox ativa.";
			return;
		}
		pill.textContent = `${lastAttackBox.status} · ${lastAttackBox.runtime || "qemu"}`;
		pill.className = lastAttackBox.status === "running" ? "pill pill-ok" : "pill pill-warn";
		const lines = [
			`SO: ${lastAttackBox.os_id} | Runtime: ${lastAttackBox.runtime || "qemu"}`,
			`Status: ${lastAttackBox.status}`,
		];
		if (lastAttackBox.ssh_command) lines.push(`SSH: ${lastAttackBox.ssh_command}`);
		if (lastAttackBox.console_command)
			lines.push(`Console: ${lastAttackBox.console_command}`);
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

	function initAttackBox(osOptions) {
		const panel = document.getElementById("attackbox-panel");
		const toggleBtn = document.getElementById("attackbox-toggle");
		const closeBtn = document.getElementById("ab-close-btn");
		const osSelect = document.getElementById("ab-os-select");
		const modeSelect = document.getElementById("ab-mode-select");
		const dryRunChk = document.getElementById("ab-dry-run");
		const upBtn = document.getElementById("ab-up-btn");
		const downBtn = document.getElementById("ab-down-btn");
		const copyBtn = document.getElementById("ab-copy-ssh");

		osSelect.replaceChildren();
		(
			osOptions || [
				"debian",
				"devuan",
				"rocky",
				"alpine",
				"freebsd",
				"openbsd",
				"netbsd",
				"omnios",
			]
		).forEach((id) => {
			osSelect.appendChild(el("option", { value: id }, id));
		});

		if (!panel || !toggleBtn) return;
		toggleBtn.addEventListener("click", () => {
			panel.hidden = !panel.hidden;
			if (!panel.hidden) refreshAttackBox();
		});
		closeBtn.addEventListener("click", () => {
			panel.hidden = true;
		});

		upBtn.addEventListener("click", async () => {
			showError("");
			const res = await apiPost("/api/attackbox/up", {
				os_id: osSelect.value,
				mode: modeSelect.value,
				dry_run: dryRunChk.checked,
				allow_system_containers: !dryRunChk.checked && modeSelect.value === "container",
			});
			if (!res.ok) {
				showError(`AttackBox erro: ${res.data.error || res.status}`);
				return;
			}
			renderAttackBoxStatus(res.data);
		});

		downBtn.addEventListener("click", async () => {
			showError("");
			const res = await apiPost("/api/attackbox/down", {});
			if (!res.ok) {
				showError(`AttackBox erro: ${res.data.error || res.status}`);
				return;
			}
			renderAttackBoxStatus({ status: "stopped" });
		});

		copyBtn.addEventListener("click", async () => {
			const cmd = lastAttackBox && lastAttackBox.ssh_command;
			const ok = await copyText(cmd || "");
			copyBtn.textContent = ok ? "Copiado!" : "Sem SSH";
			setTimeout(() => {
				copyBtn.textContent = "Copiar SSH";
			}, 1500);
		});
	}

	/** Show or hide the topbar toggle; hides the drawer when not shown. */
	function setToggleVisible(visible) {
		const toggleBtn = document.getElementById("attackbox-toggle");
		const panel = document.getElementById("attackbox-panel");
		if (toggleBtn) toggleBtn.hidden = !visible;
		if (panel && !visible) panel.hidden = true;
	}

	window.PolyAttackBox = {
		setToggleVisible,
		initAttackBox,
		renderAttackBoxStatus,
		refreshAttackBox,
	};
})();
