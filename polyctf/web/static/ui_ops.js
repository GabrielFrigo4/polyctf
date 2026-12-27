(() => {
	"use strict";

	const { el, box, button, apiPost, showError, isSafeLoopbackUrl, copyText } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	function runtimeOf(track) {
		return track.runtime || "qemu";
	}

	function controls(track, osId) {
		const pill = el("span", { class: "pill", role: "status" }, "Parada");
		const links = el("div", { class: "badge-row" });
		const details = el("pre", { class: "vm-details muted" });
		let lastSsh = "";
		const draw = (inst, extra) => {
			links.replaceChildren();
			if (!inst) {
				pill.textContent = "Parada";
				pill.className = "pill";
				details.className = "vm-details is-empty muted";
				details.textContent = "Nenhuma instância ativa para esta combinação.";
				return;
			}
			details.className = "vm-details muted";
			pill.textContent = `${inst.status} · ${inst.runtime || runtimeOf(track)}`;
			pill.className = inst.status === "running" ? "pill pill-ok" : "pill pill-warn";
			Object.entries(inst.ports || {}).forEach(([guest, host]) => {
				const url = `http://127.0.0.1:${host}`;
				if (guest !== "22" && isSafeLoopbackUrl(url)) {
					links.append(
						el(
							"a",
							{
								href: url,
								target: "_blank",
								rel: "noopener noreferrer",
								class: "pill pill-ok",
							},
							`:${guest} -> ${url}`,
						),
					);
				}
			});
			lastSsh = inst.ssh_command || (extra && extra.ssh_command) || lastSsh;
			details.textContent = [
				`Status: ${inst.status}`,
				lastSsh && `SSH: ${lastSsh}`,
				extra && extra.console_command && `Console: ${extra.console_command}`,
			]
				.filter(Boolean)
				.join("\n");
		};
		let pollTimer = null;
		const stopPoll = () => {
			if (pollTimer) {
				clearTimeout(pollTimer);
				pollTimer = null;
			}
		};
		const BUSY = new Set(["downloading", "starting", "provisioning", "stopping", "pending"]);
		const sync = async (extra) => {
			stopPoll();
			const rt = await window.PolyStore.refreshRuntime();
			const inst = rt.instances.find((i) => i.track_id === track.id && i.os_id === osId);
			draw(inst, extra);
			if (inst && BUSY.has(String(inst.status || "").toLowerCase()) && card.isConnected) {
				pollTimer = setTimeout(() => {
					if (card.isConnected) sync().catch(() => {});
				}, 2500);
			}
		};
		let busy = false;
		const act = (path, label, btnEl) => async () => {
			if (busy) return;
			busy = true;
			const orig = btnEl ? btnEl.textContent : "";
			if (btnEl) { btnEl.disabled = true; btnEl.textContent = `${label}...`; }
			showError("");
			try {
				const rt = runtimeOf(track);
				const res = await apiPost(path, {
					track_id: track.id,
					os_id: osId,
					dry_run: false,
					runtime: rt,
					allow_system_containers: rt !== "qemu",
				});
				if (!res.ok) { showError(res.data.error || `Falha: ${label}`); return; }
				await sync(res.data);
			} finally {
				busy = false;
				if (btnEl) { btnEl.disabled = false; btnEl.textContent = orig; }
			}
		};
		const copy = button("Copiar SSH", "", async () => {
			copy.textContent = (await copyText(lastSsh)) ? "Copiado!" : "Sem SSH";
			setTimeout(() => {
				copy.textContent = "Copiar SSH";
			}, 1500);
		});
		const upB = button("Subir", "btn-primary", null);
		const downB = button("Parar", "", null);
		const resetB = button("Reset", "btn-warn", null);
		upB.addEventListener("click", act("/api/vm/up", "Subindo", upB));
		downB.addEventListener("click", act("/api/vm/down", "Parando", downB));
		resetB.addEventListener("click", act("/api/vm/reset", "Resetando", resetB));
		const bar = box("div", { class: "vm-controls" }, upB, downB, resetB, copy);
		const head = box("div", { class: "row-between" }, el("h2", null, "Alvo"), pill);
		const card = box("section", { class: "card op-target-card" }, head, bar, links, details);
		sync().catch((e) => showError(e.message));
		return card;
	}

	function flagCard(track, osId, level, onSolved) {
		const input = el("input", {
			class: "input",
			id: "flag-input",
			type: "text",
			autocomplete: "off",
			required: true,
			placeholder: `${track.flag_prefix || "POLYCTF"}{...}`,
			"aria-label": "Flag",
		});
		const fb = el("div", { class: "feedback", role: "status", "aria-live": "polite" });
		const actions = box("div", { class: "flag-actions" }, button("Validar Flag", "btn-primary", null, { type: "submit" }));
		const form = box("form", { class: "flag-form flag-form-compact" }, input, actions);
		form.addEventListener("submit", async (evt) => {
			evt.preventDefault();
			const res = await apiPost("/api/flags/submit", {
				track_id: track.id,
				os_id: osId,
				level: level.number,
				flag: input.value,
			});
			if (!res.ok) {
				window.PolyStore.playSfx("error");
				fb.textContent = `Erro: ${res.data.error || "requisição inválida"}`;
			} else if (res.data.valid) {
				window.PolyStore.playSfx("flagCapture");
				fb.textContent = res.data.already_solved
					? "Flag válida (nível já resolvido)."
					: `Flag aceita! +${res.data.points} pts · Total: ${res.data.total_score} pts`;
				input.value = "";
				onSolved();
			} else {
				window.PolyStore.playSfx("error");
				fb.textContent = "Flag incorreta para esta trilha, SO e nível.";
			}
		});
		const card = box("section", { class: "card op-flag-card" }, el("h2", null, "Submeter Flag"), form, fb);
		if (track.has_verifier) {
			const out = el("pre", { class: "doc", hidden: true });
			const run = button("Executar Verificador", "", async () => {
				run.disabled = true;
				const res = await apiPost(
					`/api/tracks/${encodeURIComponent(track.id)}/verify`,
					{},
				);
				run.disabled = false;
				out.hidden = false;
				out.textContent = res.ok
					? `${res.data.passed ? "PASSOU" : "FALHOU"} (rc=${res.data.returncode})\n${res.data.stdout || ""}${res.data.stderr || ""}`
					: res.data.error || "Erro";
			});
			actions.append(run);
			card.append(out);
		}
		return card;
	}

	async function renderOp(container, params) {
		const store = window.PolyStore;
		const track = await store.getTrack(params.trackId);
		const level =
			(track.levels || []).find((l) => l.number === Number(params.level)) ||
			track.levels[0];
		store.setLastOp(track.id, params.osId, level.number);
		await store.refreshRuntime().catch(() => null);
		const hasMultiLevels = (track.levels || []).length > 1;
		const levels = hasMultiLevels
			? box(
					"div",
					{ class: "stepper", role: "group", "aria-label": "Níveis" },
					...track.levels.map((l) =>
						button(
							`L${l.number} ${l.title}`,
							`step-btn${l.number === level.number ? " btn-active" : ""}`,
							() => navigate(`#op/${track.id}/${params.osId}/${l.number}`),
							{ "aria-current": l.number === level.number ? "true" : null },
						),
					),
				)
			: null;
		const hq = window.PolyOpsHQ.panel(track, params.osId, level);
		const refresh = () => store.refreshRuntime().catch(() => null);
		const abCard = window.PolyAttackBox && typeof window.PolyAttackBox.buildCard === "function"
			? window.PolyAttackBox.buildCard()
			: null;
		const head = box(
			"header",
			{ class: "screen-head" },
			button("← Lobby", "btn-ghost", () => navigate(`#lobby/${track.id}`)),
			el("h1", null, `${track.codename} · L${level.number} ${level.title}`),
			el("span", { class: "pill" }, params.osId),
			el("span", { class: "pill" }, `${level.points} pts`),
		);
		const sideItems = [controls(track, params.osId), flagCard(track, params.osId, level, refresh), abCard].filter(Boolean);
		const grid = box(
			"div",
			{ class: "op-grid" },
			box("div", { class: "op-main" }, window.PolyOpsIntel.render(track, level, params.osId, hq)),
			box("aside", { class: "op-side" }, ...sideItems),
		);
		const parts = [head, levels, grid].filter(Boolean);
		container.append(box("section", { class: "screen screen-op" }, ...parts));
	}

	window.PolyOps = { render: renderOp };
})();
