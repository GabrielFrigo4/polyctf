(() => {
	"use strict";

	const { el, box, button, api, bindRovingKeys } = window.PolyAPI;
	const { createDocView } = window.PolyMD;

	function levelsTable(track, solvedKeys, osId) {
		const rows = (track.levels || []).map((lv) => {
			const done =
				solvedKeys instanceof Set
					? solvedKeys.has(`${track.id}:${osId}:${lv.number}`)
					: Boolean(
							window.PolyStore &&
							window.PolyStore.isSolved(track.id, osId, lv.number),
						);
			const status = done
				? el("span", { class: "badge ok" }, "Resolvido")
				: el("span", { class: "badge" }, "Aberto");
			return el("tr", {}, [
				el("td", {}, `L${lv.number}`),
				el("td", {}, lv.title || lv.name || ""),
				el("td", {}, lv.category || ""),
				el("td", {}, String(lv.port || "")),
				el("td", {}, String(lv.points || 0)),
				el("td", {}, [status]),
			]);
		});
		const table = el("table", { class: "matrix" }, [
			el("thead", {}, [
				el("tr", {}, [
					el("th", {}, "Nível"),
					el("th", {}, "Nome"),
					el("th", {}, "Categoria"),
					el("th", {}, "Porta"),
					el("th", {}, "Pts"),
					el("th", {}, "Status"),
				]),
			]),
			el("tbody", {}, rows),
		]);
		return el("div", { class: "table-wrap" }, [table]);
	}

	function briefingPanel(track, solvedKeys, osId) {
		const wrap = box("intel-body");
		wrap.appendChild(
			el("p", { class: "lead" }, track.summary || track.description || "Sem descrição."),
		);
		wrap.appendChild(levelsTable(track, solvedKeys, osId));
		return wrap;
	}

	function dossierPanel(track) {
		const wrap = box("intel-body");
		if (!track.has_dossier) {
			wrap.appendChild(
				el("p", { class: "muted" }, "Esta operação não possui dossiê narrativo."),
			);
			return wrap;
		}
		const holder = box("md-slot", [el("p", { class: "muted" }, "Carregando dossiê...")]);
		wrap.appendChild(holder);
		api(`/api/dossier/${encodeURIComponent(track.id)}`)
			.then((data) => {
				holder.replaceChildren(
					createDocView(data.content || "", {
						emptyText: "Dossiê vazio.",
						initialMode: "formatted",
					}),
				);
			})
			.catch((err) => {
				holder.replaceChildren(
					el("p", { class: "muted" }, `Erro ao carregar dossiê: ${err.message}`),
				);
			});
		return wrap;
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
		const viewer = el("pre", { class: "doc" }, "Selecione um arquivo acima.");
		const load = (name) => {
			viewer.textContent = `Carregando ${name}...`;
			api(`/api/leaks/${encodeURIComponent(track.id)}/${encodeURIComponent(name)}`)
				.then((data) => {
					viewer.textContent = data.content || "";
				})
				.catch((err) => {
					viewer.textContent = `Erro: ${err.message}`;
				});
		};
		files.forEach((name, idx) => {
			const pill = button(
				name,
				() => {
					bar.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
					pill.classList.add("active");
					load(name);
				},
				`pill${idx === 0 ? " active" : ""}`,
			);
			bar.appendChild(pill);
		});
		wrap.append(bar, viewer);
		load(files[0]);
		return wrap;
	}

	function almanacPanel(track, opts) {
		const options = opts || {};
		const wrap = box("intel-body");
		if (!track.has_almanac) {
			wrap.appendChild(
				el("p", { class: "muted" }, "Esta operação não possui almanaque próprio."),
			);
			return wrap;
		}
		const topRow = box("row");
		const bar = box("pill-row");
		topRow.appendChild(bar);
		if (!options.hideGlobalLink) {
			topRow.appendChild(
				button(
					"Abrir no Almanaque global",
					() =>
						window.PolyRouter &&
						window.PolyRouter.navigate(
							`#almanac/manual/${encodeURIComponent(track.id)}`,
						),
					"btn btn-sm",
				),
			);
		}
		const holder = box("md-slot", [el("p", { class: "muted" }, "Carregando almanaque...")]);
		const load = (vol) => {
			const qs = vol ? `?volume=${encodeURIComponent(vol)}` : "";
			holder.replaceChildren(el("p", { class: "muted" }, "Carregando volume..."));
			api(`/api/almanac/${encodeURIComponent(track.id)}${qs}`)
				.then((data) => {
					const vols = data.volumes || [];
					if (!bar.childElementCount && vols.length > 1) {
						vols.forEach((v, idx) => {
							const pill = button(
								v.replace(/\.md$/i, ""),
								() => {
									bar.querySelectorAll(".pill").forEach((p) =>
										p.classList.remove("active"),
									);
									pill.classList.add("active");
									load(v);
								},
								`pill${idx === 0 ? " active" : ""}`,
							);
							bar.appendChild(pill);
						});
					}
					holder.replaceChildren(
						createDocView(data.content || "", {
							emptyText: "Almanaque vazio.",
							initialMode: "formatted",
						}),
					);
				})
				.catch((err) => {
					holder.replaceChildren(el("p", { class: "muted" }, `Erro: ${err.message}`));
				});
		};
		wrap.append(topRow, holder);
		load("");
		return wrap;
	}

	function writeupPanel(track, osId) {
		const wrap = box("intel-body");
		const holder = box("md-slot");
		const btn = button(
			"Abrir Writeup Oficial",
			async () => {
				btn.disabled = true;
				holder.replaceChildren(
					el("p", { class: "muted" }, "Verificando desbloqueio..."),
				);
				try {
					const lvl =
						(track.levels && track.levels[0] && track.levels[0].number) || 1;
					const targetOs =
						osId || (track.supported_oses && track.supported_oses[0]) || "debian";
					const data = await api(
						`/api/writeup/${encodeURIComponent(track.id)}/${encodeURIComponent(targetOs)}/${lvl}`,
					);
					holder.replaceChildren(
						createDocView(data.content || "", {
							emptyText: "Writeup vazio.",
							initialMode: "formatted",
						}),
					);
				} catch (err) {
					holder.replaceChildren(
						el(
							"p",
							{ class: "muted" },
							`Bloqueado até resolver pelo menos 1 nível (${err.message}).`,
						),
					);
					btn.disabled = false;
				}
			},
			"btn",
		);
		wrap.append(btn, holder);
		return wrap;
	}

	function buildIntelTabs(track, solvedKeys, osId, hqCard) {
		const tabs = [
			{
				id: "briefing",
				label: "Briefing",
				render: () => briefingPanel(track, solvedKeys, osId),
			},
		];
		if (track.has_almanac) {
			tabs.push({ id: "almanac", label: "Almanaque", render: () => almanacPanel(track) });
		}
		if (track.has_dossier) {
			tabs.push({ id: "dossier", label: "Dossiê", render: () => dossierPanel(track) });
		}
		if ((track.leak_files || []).length) {
			tabs.push({ id: "leaks", label: "Leaks", render: () => leaksPanel(track) });
		}
		tabs.push({ id: "writeup", label: "Writeup", render: () => writeupPanel(track, osId) });
		if (hqCard) {
			tabs.push({ id: "hq", label: "Operador HQ", render: () => hqCard });
		}

		const card = box("card intel-card");
		const list = el("div", {
			class: "tab-bar",
			role: "tablist",
			"aria-label": "Inteligência da operação",
		});
		const panel = el("div", { class: "tab-panel", role: "tabpanel" });
		const rendered = new Map();

		function activate(tabId) {
			list.querySelectorAll(".tab-btn").forEach((b) => {
				const on = b.dataset.tab === tabId;
				b.classList.toggle("active", on);
				b.setAttribute("aria-selected", on ? "true" : "false");
				b.tabIndex = on ? 0 : -1;
			});
			if (!rendered.has(tabId)) {
				const def = tabs.find((t) => t.id === tabId);
				if (def) rendered.set(tabId, def.render());
			}
			panel.replaceChildren(rendered.get(tabId));
		}

		tabs.forEach((t, idx) => {
			const b = el(
				"button",
				{
					type: "button",
					class: `tab-btn${idx === 0 ? " active" : ""}`,
					role: "tab",
					"data-tab": t.id,
					"aria-selected": idx === 0 ? "true" : "false",
					tabindex: idx === 0 ? "0" : "-1",
				},
				t.label,
			);
			b.addEventListener("click", () => activate(t.id));
			list.appendChild(b);
		});
		bindRovingKeys(list, ".tab-btn", "horizontal");
		card.append(list, panel);
		activate(tabs[0].id);
		return card;
	}

	window.PolyOpsIntel = { buildIntelTabs, almanacPanel, render: buildIntelTabs };
})();
