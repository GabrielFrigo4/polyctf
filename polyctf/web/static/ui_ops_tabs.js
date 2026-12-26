(() => {
	"use strict";

	const { el, box, button, api } = window.PolyAPI;
	const { createDocView } = window.PolyMD;

	function highlightCode(codeEl, content, filename) {
		const hl = window.PolyMDHL;
		if (hl && typeof hl.highlight === "function") {
			const ext = (filename || "").split(".").pop() || "";
			hl.highlight(codeEl, content || "", ext);
			return;
		}
		codeEl.textContent = content || "";
	}

	function leaksPanel(track) {
		const wrap = box("intel-body");
		const files = track.leak_files || [];
		if (!files.length) {
			wrap.appendChild(
				el("p", { class: "muted" }, "Nenhum artefato vazado para esta operação."),
			);
			return wrap;
		}
		const bar = box("pill-row");
		const metaBar = box("leak-meta-bar");
		const shaBadge = el("span", { class: "pill pill-sha" }, "SHA-256: —");
		const sizeBadge = el("span", { class: "pill" }, "0 B");
		const dlLink = el(
			"a",
			{
				class: "btn btn-sm btn-primary",
				href: "#",
				download: "",
				rel: "noopener noreferrer",
			},
			"Baixar arquivo",
		);
		metaBar.append(shaBadge, sizeBadge, dlLink);
		const codeEl = el("code", {}, "Selecione um arquivo acima.");
		const viewer = el("pre", { class: "doc leak-viewer" }, [codeEl]);
		const load = (name) => {
			codeEl.textContent = `Carregando ${name}...`;
			shaBadge.textContent = "SHA-256: calculando...";
			const rawUrl = `/api/leaks/${encodeURIComponent(track.id)}/${encodeURIComponent(name)}`;
			dlLink.setAttribute("href", rawUrl);
			dlLink.setAttribute("download", name);
			api(`${rawUrl}?format=json`)
				.then((data) => {
					const digest = String(data.sha256 || "");
					shaBadge.textContent = digest
						? `SHA-256: ${digest.slice(0, 16)}… ✓`
						: "SHA-256: indisponível";
					shaBadge.title = digest;
					sizeBadge.textContent = `${Number(data.size || 0)} B`;
					if (data.download_url) dlLink.setAttribute("href", data.download_url);
					highlightCode(codeEl, data.content || "", name);
				})
				.catch((err) => {
					shaBadge.textContent = "SHA-256: erro";
					codeEl.textContent = `Erro: ${err.message}`;
				});
		};
		files.forEach((name, idx) => {
			const pill = button(
				name,
				() => {
					window.PolyStore.playSfx("click");
					bar.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
					pill.classList.add("active");
					load(name);
				},
				`pill${idx === 0 ? " active" : ""}`,
			);
			bar.appendChild(pill);
		});
		wrap.append(bar, metaBar, viewer);
		load(files[0]);
		return wrap;
	}

	function microObjectivesPanel(track) {
		const wrap = box("intel-body");
		const store = window.PolyStore;
		const saved = store.getChecklist(track.id);
		const items = [
			{ key: "recon", label: "Reconhecimento inicial do alvo e portas abertas" },
			{ key: "intel", label: "Leitura do Briefing, Dossiê e artefatos/leaks" },
		];
		(track.levels || []).forEach((lv) => {
			items.push({
				key: `lvl-${lv.number}`,
				label: `L${lv.number}: ${lv.title || lv.name || "Concluir objetivo"}`,
			});
		});
		items.push({ key: "notes", label: "Registrar evidências no Diário de Campo" });
		const statusEl = el("p", { class: "muted" }, "");
		const list = el("ul", { class: "checklist" });
		const updateCount = () => {
			const cur = store.getChecklist(track.id);
			const done = items.filter((it) => cur[it.key]).length;
			statusEl.textContent = `${done}/${items.length} micro-objetivos concluídos.`;
		};
		items.forEach((it) => {
			const cb = el("input", { type: "checkbox", checked: Boolean(saved[it.key]) });
			cb.addEventListener("change", () => {
				store.setChecklistItem(track.id, it.key, cb.checked);
				store.playSfx("click");
				updateCount();
			});
			list.append(
				el("li", { class: "checklist-item" }, [
					el("label", { class: "toggle" }, [cb, el("span", null, it.label)]),
				]),
			);
		});
		updateCount();
		wrap.append(statusEl, list);
		return wrap;
	}

	function fieldNotesPanel(track) {
		const wrap = box("intel-body");
		const store = window.PolyStore;
		const savedHint = el("span", { class: "pill pill-muted" }, "Salvo localmente");
		const area = el("textarea", {
			class: "field-notes-area",
			rows: "10",
			placeholder:
				"Anote comandos, hipóteses, portas, hashes e achados desta operação (persistido no navegador)...",
			"aria-label": "Diário de campo da operação",
		});
		area.value = store.getFieldNotes(track.id);
		let timer = null;
		area.addEventListener("input", () => {
			savedHint.textContent = "Salvando...";
			clearTimeout(timer);
			timer = setTimeout(() => {
				store.setFieldNotes(track.id, area.value);
				savedHint.textContent = "Salvo localmente";
			}, 250);
		});
		wrap.append(
			box("row-between wrap", [el("strong", null, "Diário de Campo"), savedHint]),
			area,
		);
		return wrap;
	}

	function tutorialPanel(track, level) {
		const wrap = box("intel-body");
		const levels = track.levels || [{ number: 1, title: "Nível 1" }];
		let activeLevel = (level && level.number) || levels[0].number || 1;
		const bar = box("pill-row");
		const holder = box("md-slot", [el("p", { class: "muted" }, "Carregando walkthrough...")]);
		const load = (lvl) => {
			activeLevel = lvl;
			holder.replaceChildren(
				el("p", { class: "muted" }, `Carregando walkthrough do nível ${lvl}...`),
			);
			api(`/api/tracks/${encodeURIComponent(track.id)}/tutorial/${lvl}`)
				.then((data) => {
					holder.replaceChildren(
						createDocView(data.content || "", {
							emptyText: "Walkthrough vazio para este nível.",
							initialMode: "formatted",
						}),
					);
				})
				.catch((err) => {
					holder.replaceChildren(
						el(
							"p",
							{ class: "muted" },
							`Walkthrough indisponível para L${lvl}: ${err.message}`,
						),
					);
				});
		};
		levels.forEach((lv) => {
			const pill = button(
				`L${lv.number}`,
				() => {
					window.PolyStore.playSfx("click");
					bar.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
					pill.classList.add("active");
					load(lv.number);
				},
				`pill${lv.number === activeLevel ? " active" : ""}`,
			);
			bar.appendChild(pill);
		});
		wrap.append(bar, holder);
		load(activeLevel);
		return wrap;
	}

	window.PolyOpsTabs = {
		leaksPanel,
		microObjectivesPanel,
		fieldNotesPanel,
		tutorialPanel,
	};
})();
