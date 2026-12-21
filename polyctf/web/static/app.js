(() => {
	"use strict";

	const state = {
		tracks: [],
		osCatalog: {},
		selectedTrackId: null,
		selectedOs: "debian64",
		selectedLevel: 1,
		runtime: { score: 0, solves: [], instances: [] },
		lastVmResponse: null,
	};

	function el(tag, attrs, text) {
		const node = document.createElement(tag);
		if (attrs) {
			Object.entries(attrs).forEach(([k, v]) => {
				if (k === "class") node.className = v;
				else node.setAttribute(k, v);
			});
		}
		if (text !== undefined && text !== null) node.textContent = String(text);
		return node;
	}

	async function apiGet(path) {
		const resp = await fetch(path, { headers: { Accept: "application/json" } });
		return resp.json();
	}

	async function apiPost(path, payload) {
		const resp = await fetch(path, {
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-PolyCTF-Request": "1",
			},
			body: JSON.stringify(payload),
		});
		return { ok: resp.ok, data: await resp.json() };
	}

	function currentTrack() {
		return state.tracks.find((t) => t.id === state.selectedTrackId) || state.tracks[0];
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
		pill.textContent = info.ready
			? `Doctor: OK (${info.accel})`
			: `Doctor: Dry-Run (${info.iso_builder})`;
		pill.className = info.ready ? "pill pill-ok" : "pill pill-warn";
	}

	function renderAll() {
		const track = currentTrack();
		if (!track) return;

		document.getElementById("score-value").textContent = `${state.runtime.score} pts`;
		document.getElementById("solve-summary").textContent =
			`${state.runtime.solves.length} niveis resolvidos`;
		document.getElementById("track-summary").textContent = track.summary;

		const stepper = document.getElementById("level-stepper");
		stepper.replaceChildren();
		track.levels.forEach((lvl) => {
			const solved = isSolved(track.id, state.selectedOs, lvl.number);
			const cls = `btn step-btn${lvl.number === state.selectedLevel ? " btn-active" : ""}`;
			const btn = el("button", { type: "button", class: cls });
			btn.appendChild(el("span", null, `L${lvl.number} ${lvl.title}`));
			btn.appendChild(
				el(
					"span",
					{ class: solved ? "pill pill-ok" : "pill" },
					solved ? "OK" : `${lvl.points}`,
				),
			);
			btn.addEventListener("click", () => {
				state.selectedLevel = lvl.number;
				renderAll();
			});
			stepper.appendChild(btn);
		});

		const switcher = document.getElementById("os-switcher");
		switcher.replaceChildren();
		track.supported_oses.forEach((osId) => {
			const meta = state.osCatalog[osId] || { display_name: osId, hardcore: false };
			const cls = `btn${osId === state.selectedOs ? " btn-active" : ""}${meta.hardcore ? " pill-hardcore" : ""}`;
			const label = meta.hardcore ? `${osId} (Hardcore)` : osId;
			const btn = el("button", { type: "button", class: cls }, label);
			btn.addEventListener("click", () => {
				state.selectedOs = osId;
				state.lastVmResponse = null;
				renderAll();
			});
			switcher.appendChild(btn);
		});

		const lvl =
			track.levels.find((l) => l.number === state.selectedLevel) || track.levels[0];
		document.getElementById("stage-title").textContent =
			`${track.codename} - Nivel ${lvl.number}: ${lvl.title}`;
		document.getElementById("stage-meta").textContent =
			`Categoria: ${lvl.category} | Porta guest: ${lvl.port} | Pontos: ${lvl.points}`;
		document.getElementById("level-briefing").textContent = lvl.briefing;

		const diffBox = document.getElementById("os-diff-box");
		diffBox.textContent =
			lvl.os_notes[state.selectedOs] || "Sem notas especificas para este SO.";

		const hintsBox = document.getElementById("hints-box");
		hintsBox.replaceChildren();
		(lvl.hints || []).forEach((hint, idx) => {
			const det = el("details");
			det.appendChild(el("summary", null, `Dica ${idx + 1}`));
			det.appendChild(el("p", { class: "muted" }, hint));
			hintsBox.appendChild(det);
		});

		renderVmState(track.id, state.selectedOs);
	}

	function renderVmState(trackId, osId) {
		const inst = state.runtime.instances.find(
			(i) => i.track_id === trackId && i.os_id === osId,
		);
		const pill = document.getElementById("vm-status-pill");
		const details = document.getElementById("vm-details");
		if (!inst) {
			pill.textContent = "Parada";
			pill.className = "pill";
			details.textContent =
				"Nenhuma instancia ativa para esta combinacao de Trilha + SO.";
			return;
		}
		pill.textContent = inst.status;
		pill.className = inst.status === "running" ? "pill pill-ok" : "pill pill-warn";
		const lines = [
			`Status: ${inst.status}`,
			`Portas 127.0.0.1: ${JSON.stringify(inst.ports)}`,
		];
		if (state.lastVmResponse && state.lastVmResponse.ssh_command) {
			lines.push(`SSH: ${state.lastVmResponse.ssh_command}`);
			lines.push(`ISO backend: ${state.lastVmResponse.iso_backend}`);
		}
		details.textContent = lines.join("\n");
	}

	async function refreshState() {
		state.runtime = await apiGet("/api/state");
		renderAll();
	}

	async function init() {
		renderTheme();
		const [doc, tracksResp, runtime] = await Promise.all([
			apiGet("/api/doctor"),
			apiGet("/api/tracks"),
			apiGet("/api/state"),
		]);
		renderDoctor(doc);
		state.tracks = tracksResp.tracks || [];
		state.osCatalog = tracksResp.os_catalog || {};
		state.runtime = runtime;
		const select = document.getElementById("track-select");
		select.replaceChildren();
		state.tracks.forEach((t) => {
			select.appendChild(el("option", { value: t.id }, `${t.id} - ${t.codename}`));
		});
		if (state.tracks.length > 0) {
			state.selectedTrackId = state.tracks[0].id;
			state.selectedOs = state.tracks[0].supported_oses[0] || "debian64";
		}

		select.addEventListener("change", () => {
			state.selectedTrackId = select.value;
			state.selectedLevel = 1;
			renderAll();
		});

		document.getElementById("theme-toggle").addEventListener("click", () => {
			const next =
				document.documentElement.getAttribute("data-theme") === "light"
					? "dark"
					: "light";
			localStorage.setItem("polyctf-theme", next);
			renderTheme();
		});

		document.getElementById("btn-up").addEventListener("click", async () => {
			const dryRun = document.getElementById("dry-run-toggle").checked;
			const res = await apiPost("/api/vm/up", {
				track_id: state.selectedTrackId,
				os_id: state.selectedOs,
				dry_run: dryRun,
			});
			state.lastVmResponse = res.data;
			await refreshState();
		});

		document.getElementById("btn-down").addEventListener("click", async () => {
			await apiPost("/api/vm/down", {
				track_id: state.selectedTrackId,
				os_id: state.selectedOs,
			});
			state.lastVmResponse = null;
			await refreshState();
		});

		document.getElementById("btn-reset").addEventListener("click", async () => {
			const dryRun = document.getElementById("dry-run-toggle").checked;
			const res = await apiPost("/api/vm/reset", {
				track_id: state.selectedTrackId,
				os_id: state.selectedOs,
				dry_run: dryRun,
			});
			state.lastVmResponse = res.data;
			await refreshState();
		});

		document.getElementById("flag-form").addEventListener("submit", async (evt) => {
			evt.preventDefault();
			const input = document.getElementById("flag-input");
			const fb = document.getElementById("flag-feedback");
			const res = await apiPost("/api/flags/submit", {
				track_id: state.selectedTrackId,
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

		renderAll();
	}

	document.addEventListener("DOMContentLoaded", init);
})();
