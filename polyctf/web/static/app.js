(() => {
	"use strict";

	const { el, showError, apiGet, apiPost, isSafeLoopbackUrl, copyText } = window.PolyAPI;
	const { initAttackBox, renderAttackBoxStatus } = window.PolyAttackBox;

	const DEFAULT_VM_OSES = ["debian", "rocky", "alpine", "freebsd", "openbsd", "netbsd", "omnios"];
	const FALLBACK_CONTAINERS = {
		linux: { runtime: "incus", oses: ["debian", "rocky", "alpine"] },
		freebsd: { runtime: "jail", oses: ["freebsd", "devuan", "alpine"] },
		illumos: { runtime: "zone", oses: ["omnios", "devuan", "alpine"] },
	};

	const state = {
		section: "vms",
		hostOs: "linux",
		detectedHostOs: "linux",
		catalog: null,
		osCatalog: {},
		tracks: [],
		selectedTrackId: null,
		selectedOs: "debian",
		selectedLevel: 1,
		runtime: { score: 0, solves: [], instances: [], attackbox: null },
		lastVmResponse: null,
	};

	function vmOsList() {
		return (state.catalog && state.catalog.vm_os_ids) || DEFAULT_VM_OSES;
	}

	function containerProfile(host) {
		const map = (state.catalog && state.catalog.container_profiles) || FALLBACK_CONTAINERS;
		return map[host] || null;
	}

	function sectionTracks() {
		return state.tracks.filter((t) => {
			const sec = t.section || "vms";
			if (sec !== state.section) return false;
			if (state.section === "containers") {
				return t.host_os === "any" || t.host_os === state.hostOs;
			}
			return true;
		});
	}

	function currentTrack() {
		const list = sectionTracks();
		return list.find((t) => t.id === state.selectedTrackId) || list[0] || null;
	}

	function activeRuntime() {
		const trk = currentTrack();
		if (state.section === "containers") {
			const prof = containerProfile(state.hostOs);
			return (prof && prof.runtime) || (trk && trk.runtime) || "incus";
		}
		return (trk && trk.runtime) || "qemu";
	}

	function isSolved(trackId, osId, levelNum) {
		return state.runtime.solves.some(
			(s) => s.track_id === trackId && s.os_id === osId && s.level === levelNum,
		);
	}

	function renderTheme() {
		const saved = localStorage.getItem("polyctf-theme") || "dark";
		document.documentElement.setAttribute("data-theme", saved);
	}

	function renderDoctor(info) {
		const pill = document.getElementById("doctor-pill");
		const host = info.host_os || state.detectedHostOs;
		pill.textContent = info.ready
			? `Doctor: OK (${info.accel} | ${host})`
			: `Doctor: Dry-Run (${host})`;
		pill.className = info.ready ? "pill pill-ok" : "pill pill-warn";
	}

	function populateTrackSelect() {
		const select = document.getElementById("track-select");
		const list = sectionTracks();
		select.replaceChildren();
		if (list.length === 0) {
			select.appendChild(el("option", { value: "" }, "Nenhuma trilha nesta secao"));
			state.selectedTrackId = null;
			return;
		}
		list.forEach((t) => {
			select.appendChild(el("option", { value: t.id }, `${t.id} - ${t.codename}`));
		});
		if (!list.some((t) => t.id === state.selectedTrackId)) {
			state.selectedTrackId = list[0].id;
		}
		select.value = state.selectedTrackId;
	}

	function osListForCurrentView(track) {
		if (state.section === "containers") {
			const prof = containerProfile(state.hostOs);
			return prof ? prof.oses : [];
		}
		if (state.section === "specialized") {
			return vmOsList();
		}
		if (track && Array.isArray(track.supported_oses) && track.supported_oses.length) {
			return track.supported_oses;
		}
		return vmOsList();
	}

	function renderMatrix(track) {
		const card = document.getElementById("matrix-card");
		const wrap = document.getElementById("binexp-matrix");
		card.hidden = state.section !== "binexp" || !track;
		if (card.hidden) return;
		const oses = vmOsList();
		const table = el("table", { class: "matrix" });
		const thead = el("thead");
		const hrow = el("tr");
		hrow.appendChild(el("th", null, "Nivel"));
		oses.forEach((osId) => hrow.appendChild(el("th", null, osId)));
		thead.appendChild(hrow);
		table.appendChild(thead);

		const tbody = el("tbody");
		track.levels.forEach((lvl) => {
			const tr = el("tr");
			tr.appendChild(el("td", null, `L${lvl.number} ${lvl.title}`));
			oses.forEach((osId) => {
				const td = el("td");
				const solved = isSolved(track.id, osId, lvl.number);
				const active = lvl.number === state.selectedLevel && osId === state.selectedOs;
				const cls = `btn cell-btn${solved ? " pill-ok" : ""}${active ? " btn-active" : ""}`;
				const btn = el("button", { type: "button", class: cls }, solved ? "OK" : "Abrir");
				btn.addEventListener("click", () => {
					state.selectedLevel = lvl.number;
					state.selectedOs = osId;
					state.lastVmResponse = null;
					renderAll();
				});
				td.appendChild(btn);
				tr.appendChild(td);
			});
			tbody.appendChild(tr);
		});
		table.appendChild(tbody);
		wrap.replaceChildren(table);
	}

	function renderVmState(trackId, osId) {
		const inst = state.runtime.instances.find(
			(i) => i.track_id === trackId && i.os_id === osId,
		);
		const pill = document.getElementById("vm-status-pill");
		const links = document.getElementById("service-links");
		const details = document.getElementById("vm-details");
		links.replaceChildren();
		if (!inst) {
			pill.textContent = "Parada";
			pill.className = "pill";
			details.textContent = "Nenhuma instancia ativa para esta combinacao.";
			return;
		}
		pill.textContent = `${inst.status} (${inst.runtime || activeRuntime()})`;
		pill.className = inst.status === "running" ? "pill pill-ok" : "pill pill-warn";
		Object.entries(inst.ports || {}).forEach(([gPort, hPort]) => {
			if (gPort === "22") return;
			const url = `http://127.0.0.1:${hPort}`;
			if (isSafeLoopbackUrl(url)) {
				links.appendChild(
					el("a", { href: url, target: "_blank", rel: "noopener noreferrer", class: "pill pill-ok" }, `:${gPort} -> ${url}`),
				);
			}
		});
		const lines = [`Status: ${inst.status} | Runtime: ${inst.runtime || activeRuntime()}`];
		const ssh = inst.ssh_command || (state.lastVmResponse && state.lastVmResponse.ssh_command);
		if (ssh) lines.push(`SSH: ${ssh}`);
		if (state.lastVmResponse && state.lastVmResponse.console_command) {
			lines.push(`Console: ${state.lastVmResponse.console_command}`);
		}
		details.textContent = lines.join("\n");
	}

	function renderAll() {
		document.querySelectorAll(".tab-btn").forEach((btn) => {
			btn.classList.toggle("btn-active", btn.getAttribute("data-section") === state.section);
		});
		const hostCard = document.getElementById("host-filter-card");
		hostCard.hidden = state.section !== "containers";

		const sectionBanner = document.getElementById("section-banner");
		const prof = containerProfile(state.hostOs);
		if (state.section === "containers" && !prof) {
			sectionBanner.textContent = "Este host nao suporta containers de sistema nativos (incus/jail/zone). Utilize a aba VMs (7 SOs).";
			sectionBanner.hidden = false;
		} else {
			sectionBanner.hidden = true;
		}

		populateTrackSelect();
		const track = currentTrack();
		document.getElementById("score-value").textContent = `${state.runtime.score} pts`;
		document.getElementById("solve-summary").textContent = `${state.runtime.solves.length} niveis resolvidos`;

		const stepper = document.getElementById("level-stepper");
		const switcher = document.getElementById("os-switcher");
		const badges = document.getElementById("stage-badges");
		stepper.replaceChildren();
		switcher.replaceChildren();
		badges.replaceChildren();

		if (!track) {
			document.getElementById("track-summary").textContent = "Sem trilhas cadastradas nesta secao.";
			document.getElementById("stage-title").textContent = "Nenhuma trilha selecionada";
			document.getElementById("stage-meta").textContent = "";
			document.getElementById("level-briefing").textContent = "";
			document.getElementById("os-diff-box").textContent = "";
			document.getElementById("hints-box").replaceChildren();
			renderMatrix(null);
			return;
		}

		document.getElementById("track-summary").textContent = track.summary;
		const osOptions = osListForCurrentView(track);
		if (osOptions.length && !osOptions.includes(state.selectedOs)) {
			state.selectedOs = osOptions[0];
		}

		osOptions.forEach((osId) => {
			const meta = state.osCatalog[osId] || { display_name: osId, hardcore: osId === "openbsd" };
			const label = meta.hardcore ? `${osId} (Hardcore)` : osId;
			const cls = `btn${osId === state.selectedOs ? " btn-active" : ""}${meta.hardcore ? " pill-hardcore" : ""}`;
			const btn = el("button", { type: "button", class: cls }, label);
			btn.addEventListener("click", () => {
				state.selectedOs = osId;
				state.lastVmResponse = null;
				if (state.section === "specialized") {
					const match = sectionTracks().find((t) => t.primary_os === osId || t.supported_oses.includes(osId));
					if (match) state.selectedTrackId = match.id;
				}
				renderAll();
			});
			switcher.appendChild(btn);
		});

		track.levels.forEach((lvl) => {
			const solved = isSolved(track.id, state.selectedOs, lvl.number);
			const cls = `btn step-btn${lvl.number === state.selectedLevel ? " btn-active" : ""}`;
			const btn = el("button", { type: "button", class: cls });
			btn.appendChild(el("span", null, `L${lvl.number} ${lvl.title}`));
			btn.appendChild(el("span", { class: solved ? "pill pill-ok" : "pill" }, solved ? "OK" : `${lvl.points}`));
			btn.addEventListener("click", () => {
				state.selectedLevel = lvl.number;
				renderAll();
			});
			stepper.appendChild(btn);
		});

		const lvl = track.levels.find((l) => l.number === state.selectedLevel) || track.levels[0];
		state.selectedLevel = lvl.number;
		document.getElementById("stage-title").textContent = `${track.codename} - Nivel ${lvl.number}: ${lvl.title}`;
		document.getElementById("stage-meta").textContent = `Categoria: ${lvl.category} | Porta guest: ${lvl.port} | Pontos: ${lvl.points} | Runtime: ${activeRuntime()}`;
		badges.appendChild(el("span", { class: "pill" }, lvl.ephemeral_containers ? "containers efemeros" : "bare-metal"));
		if (track.style) badges.appendChild(el("span", { class: "pill" }, track.style));
		if (lvl.tier) badges.appendChild(el("span", { class: "pill" }, lvl.tier));

		document.getElementById("level-briefing").textContent = lvl.briefing;
		document.getElementById("os-diff-box").textContent =
			(lvl.os_notes && lvl.os_notes[state.selectedOs]) || "Sem notas especificas para este SO.";

		const hintsBox = document.getElementById("hints-box");
		hintsBox.replaceChildren();
		(lvl.hints || []).forEach((hint, idx) => {
			const det = el("details");
			det.appendChild(el("summary", null, `Dica ${idx + 1}`));
			det.appendChild(el("p", { class: "muted" }, hint));
			hintsBox.appendChild(det);
		});

		renderMatrix(track);
		renderVmState(track.id, state.selectedOs);
	}

	async function refreshState() {
		state.runtime = await apiGet("/api/state");
		if (state.runtime.attackbox) renderAttackBoxStatus(state.runtime.attackbox);
		renderAll();
	}

	async function init() {
		renderTheme();
		try {
			const [doc, tracksResp, runtime, catalog] = await Promise.all([
				apiGet("/api/doctor"),
				apiGet("/api/tracks"),
				apiGet("/api/state"),
				apiGet("/api/catalog").catch(() => null),
			]);
			state.detectedHostOs = doc.host_os || "linux";
			state.hostOs = state.detectedHostOs;
			state.catalog = catalog;
			state.tracks = tracksResp.tracks || [];
			state.osCatalog = tracksResp.os_catalog || {};
			state.runtime = runtime;
			renderDoctor(doc);
			const hostSel = document.getElementById("host-select");
			hostSel.value = ["linux", "freebsd", "illumos"].includes(state.hostOs) ? state.hostOs : "unsupported";
			initAttackBox(vmOsList());
			if (runtime.attackbox) renderAttackBoxStatus(runtime.attackbox);
			renderAll();
		} catch (err) {
			showError(`Falha ao carregar PolyCTF: ${err.message}`);
			return;
		}

		document.querySelectorAll(".tab-btn").forEach((btn) => {
			btn.addEventListener("click", () => {
				state.section = btn.getAttribute("data-section") || "vms";
				state.selectedLevel = 1;
				document.getElementById("compare-box").hidden = true;
				document.getElementById("writeup-box").hidden = true;
				renderAll();
			});
		});

		document.getElementById("host-select").addEventListener("change", (evt) => {
			state.hostOs = evt.target.value;
			renderAll();
		});

		document.getElementById("track-select").addEventListener("change", (evt) => {
			state.selectedTrackId = evt.target.value;
			state.selectedLevel = 1;
			renderAll();
		});

		document.getElementById("theme-toggle").addEventListener("click", () => {
			const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
			localStorage.setItem("polyctf-theme", next);
			renderTheme();
		});

		document.getElementById("btn-up").addEventListener("click", async () => {
			const trk = currentTrack();
			if (!trk) return;
			showError("");
			const dryRun = document.getElementById("dry-run-toggle").checked;
			const rt = activeRuntime();
			const res = await apiPost("/api/vm/up", {
				track_id: trk.id,
				os_id: state.selectedOs,
				dry_run: dryRun,
				runtime: rt,
				allow_system_containers: !dryRun && rt !== "qemu",
			});
			if (!res.ok) {
				showError(res.data.error || `Erro ao subir ${rt}`);
				return;
			}
			state.lastVmResponse = res.data;
			await refreshState();
		});

		document.getElementById("btn-down").addEventListener("click", async () => {
			const trk = currentTrack();
			if (!trk) return;
			showError("");
			const res = await apiPost("/api/vm/down", { track_id: trk.id, os_id: state.selectedOs, runtime: activeRuntime() });
			if (!res.ok) showError(res.data.error || "Erro ao parar instancia");
			state.lastVmResponse = null;
			await refreshState();
		});

		document.getElementById("btn-reset").addEventListener("click", async () => {
			const trk = currentTrack();
			if (!trk) return;
			showError("");
			const dryRun = document.getElementById("dry-run-toggle").checked;
			const rt = activeRuntime();
			const res = await apiPost("/api/vm/reset", {
				track_id: trk.id,
				os_id: state.selectedOs,
				dry_run: dryRun,
				runtime: rt,
				allow_system_containers: !dryRun && rt !== "qemu",
			});
			if (!res.ok) {
				showError(res.data.error || "Erro no reset");
				return;
			}
			state.lastVmResponse = res.data;
			await refreshState();
		});

		document.getElementById("btn-copy-ssh").addEventListener("click", async (evt) => {
			const trk = currentTrack();
			const inst = trk && state.runtime.instances.find((i) => i.track_id === trk.id && i.os_id === state.selectedOs);
			const cmd = (inst && inst.ssh_command) || (state.lastVmResponse && state.lastVmResponse.ssh_command) || "";
			const ok = await copyText(cmd);
			evt.target.textContent = ok ? "Copiado!" : "Sem SSH";
			setTimeout(() => {
				evt.target.textContent = "Copiar SSH";
			}, 1500);
		});

		document.getElementById("btn-compare").addEventListener("click", async () => {
			const trk = currentTrack();
			const box = document.getElementById("compare-box");
			if (!trk) return;
			if (!box.hidden) {
				box.hidden = true;
				return;
			}
			try {
				const data = await apiGet(`/api/compare/${trk.id}`);
				const table = el("table", { class: "matrix" });
				const thead = el("thead");
				const hr = el("tr");
				hr.appendChild(el("th", null, "Nivel"));
				(data.os_ids || []).forEach((id) => hr.appendChild(el("th", null, id)));
				thead.appendChild(hr);
				table.appendChild(thead);
				const tbody = el("tbody");
				(data.levels || []).forEach((row) => {
					const tr = el("tr");
					tr.appendChild(el("td", null, `L${row.level} ${row.title}`));
					(data.os_ids || []).forEach((id) => {
						const cell = row.os_data[id] || {};
						tr.appendChild(el("td", null, cell.note || "-"));
					});
					tbody.appendChild(tr);
				});
				table.appendChild(tbody);
				box.replaceChildren(table);
				box.hidden = false;
			} catch (err) {
				showError(err.message);
			}
		});

		document.getElementById("btn-writeup").addEventListener("click", async () => {
			const trk = currentTrack();
			const box = document.getElementById("writeup-box");
			if (!trk) return;
			if (!box.hidden) {
				box.hidden = true;
				return;
			}
			try {
				const data = await apiGet(`/api/writeup/${trk.id}/${state.selectedOs}/${state.selectedLevel}`);
				box.textContent = data.unlocked
					? data.content || "Sem arquivo writeup.md nesta trilha."
					: "Resolva a flag deste nivel para desbloquear o writeup.";
				box.hidden = false;
			} catch (err) {
				showError(err.message);
			}
		});

		document.getElementById("flag-form").addEventListener("submit", async (evt) => {
			evt.preventDefault();
			const trk = currentTrack();
			if (!trk) return;
			const input = document.getElementById("flag-input");
			const fb = document.getElementById("flag-feedback");
			const res = await apiPost("/api/flag/submit", {
				track_id: trk.id,
				os_id: state.selectedOs,
				level: state.selectedLevel,
				flag: input.value,
			});
			if (!res.ok) {
				fb.textContent = `Erro: ${res.data.error || "requisicao invalida"}`;
				return;
			}
			if (res.data.valid) {
				fb.textContent = res.data.already_solved
					? "Flag valida (nivel ja resolvido anteriormente)."
					: `Flag aceita! +${res.data.points} pts (Total: ${res.data.total_score} pts).`;
				input.value = "";
				await refreshState();
			} else {
				fb.textContent = "Flag incorreta para esta trilha/SO/nivel.";
			}
		});
	}

	document.addEventListener("DOMContentLoaded", init);
})();
