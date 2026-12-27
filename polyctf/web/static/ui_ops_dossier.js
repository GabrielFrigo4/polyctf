(() => {
	"use strict";

	const { el, box, button, api } = window.PolyAPI;
	const { createDocView } = window.PolyMD;

	function osIconNode(osId) {
		if (window.PolyOSIcons && typeof window.PolyOSIcons.renderOsIcon === "function") {
			const node = window.PolyOSIcons.renderOsIcon(osId, 18);
			if (node) return node;
		}
		const img = el("img", {
			src: `/os_icons/${encodeURIComponent(osId)}.svg`,
			alt: osId,
			title: osId,
			class: "os-icon-sm",
			loading: "lazy",
		});
		img.addEventListener("error", () => {
			img.hidden = true;
		});
		return img;
	}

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
				? el("span", { class: "pill pill-ok" }, "Resolvido")
				: el("span", { class: "pill" }, "Aberto");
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
		const cover = el("img", {
			src: `/api/tracks/${encodeURIComponent(track.id)}/cover.svg`,
			alt: `Capa da operação ${track.codename || track.id}`,
			class: "dossier-cover",
			loading: "lazy",
		});
		cover.addEventListener("error", () => {
			cover.hidden = true;
		});
		const metaRow = box("dossier-meta-row");
		const osRow = box("os-icon-row");
		(track.supported_oses || []).forEach((id) => osRow.append(osIconNode(id)));
		metaRow.append(osRow);
		const isa = (track.target && track.target.constraints && track.target.constraints.min_isa) || track.isa || track.arch;
		if (isa) {
			metaRow.append(el("span", { class: "pill pill-ok" }, `ISA: ${(window.PolySelectData && window.PolySelectData.formatIsa) ? window.PolySelectData.formatIsa(isa) : isa}`));
		}
		wrap.append(
			cover,
			metaRow,
			el("p", { class: "lead" }, track.summary || track.description || "Sem descrição."),
			levelsTable(track, solvedKeys, osId),
		);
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
							const slug = v.replace(/\.md$/i, "");
							const m = /^vol-(\d+)-(.+)$/i.exec(slug);
							const label = m
								? `Vol. ${m[1]}: ${m[2].split("-").map((w) => (w.length <= 2 ? w : w[0].toUpperCase() + w.slice(1))).join(" ")}`
								: slug;
							const pill = button(
								label,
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
							toolbarSlot: options.toolbarSlot || null,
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
			"Abrir Solução Comentada",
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
							emptyText: "Solução comentada vazia.",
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

	window.PolyOpsDossier = {
		osIconNode,
		briefingPanel,
		dossierPanel,
		almanacPanel,
		writeupPanel,
	};
})();
