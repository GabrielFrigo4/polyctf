(() => {
	"use strict";

	const { el, box, button, bindRovingKeys } = window.PolyAPI;
	const { TERMS } = window.PolyGlossary;

	const CANONICAL_OS = [
		[
			"Windows",
			"NT / Win32 / WHPX",
			"ucrtbase -> kernel32 -> ntdll -> ntoskrnl",
			"QEMU + WHPX, AppContainer",
		],
		[
			"Linux",
			"FHS / systemd ou OpenRC",
			"glibc (ptmalloc2) ou musl (mallocng)",
			"namespaces, cgroups, seccomp, SELinux/AppArmor",
		],
		[
			"FreeBSD",
			"Base integrada + /usr/local",
			"libc na mesma árvore do kernel",
			"Jails, Capsicum, MAC Framework",
		],
		[
			"OpenBSD",
			"Base minimalista + rc.d",
			"libc + pinsyscalls / W^X estrito",
			"pledge(2), unveil(2), chroot",
		],
		[
			"NetBSD",
			"Base portável + /usr/pkg",
			"libc unificada + PaX",
			"PaX MPROTECT/ASLR, Veriexec",
		],
		[
			"illumos",
			"SVR4 + /opt + SMF",
			"libc.so.1 (única ABI oficial)",
			"Zones, Privileges(7), RBAC",
		],
	];
	const TOOLS_REF = [
		[
			"AttackBox (Escolha Livre)",
			"Contêiner leve (Incus/Docker) ou Máquina Virtual completa no sistema convidado de sua preferência.",
		],
		[
			"Enumeração de Rede",
			"ss / netstat para portas locais, curl -i para cabeçalhos HTTP, nc para banners TCP.",
		],
		[
			"Inspeção de Sistema",
			"id, ps aux, find / -perm -4000, ls -la, stat e análise de logs em /var/log.",
		],
		[
			"Análise de Binários",
			"file, ldd, readelf -l/-d, strings, objdump e verificação de PIE/NX/Canary/RELRO.",
		],
	];
	function renderGlossaryTab(highlightTerm) {
		const wrap = box("almanac-pane");
		const search = el("input", {
			type: "search",
			class: "search-input",
			placeholder: "Filtrar termos (ex.: WHPX, SUID, IDOR, libc, Jail)...",
			value: highlightTerm || "",
		});
		const list = box("gloss-grid");
		const findTerm = (window.PolyGlossary && window.PolyGlossary.findTerm) || (() => null);
		const resolvedHighlight = highlightTerm ? findTerm(highlightTerm) : null;
		const targetKey = resolvedHighlight
			? resolvedHighlight.key.toLowerCase()
			: String(highlightTerm || "")
					.trim()
					.toLowerCase();
		function draw() {
			const q = search.value.trim().toLowerCase();
			const resolvedQ = q ? findTerm(q) : null;
			list.replaceChildren();
			const matches = TERMS.filter(
				(t) =>
					!q ||
					(resolvedQ && t.key === resolvedQ.key) ||
					(t.key || "").toLowerCase().includes(q) ||
					(t.label || "").toLowerCase().includes(q) ||
					(t.cat || "").toLowerCase().includes(q) ||
					(t.short || "").toLowerCase().includes(q) ||
					(t.desc || "").toLowerCase().includes(q),
			);
			if (!matches.length) {
				list.appendChild(el("p", { class: "muted" }, "Nenhum termo encontrado."));
				return;
			}
			matches.forEach((t) => {
				const hi = Boolean(
					highlightTerm &&
					((resolvedHighlight && t.key === resolvedHighlight.key) ||
						(t.key || "").toLowerCase() === targetKey ||
						(t.label || "").toLowerCase() === targetKey),
				);
				list.appendChild(
					box(`card gloss-card${hi ? " is-highlighted" : ""}`, [
						el("div", { class: "gloss-head" }, [
							el("strong", {}, t.label || t.key),
							el("span", { class: "badge" }, t.cat || t.short || ""),
						]),
						el("p", { class: "muted" }, t.desc),
					]),
				);
			});
		}
		search.addEventListener("input", draw);
		wrap.append(search, list);
		draw();
		return wrap;
	}
	function renderSystemsTab() {
		const rows = CANONICAL_OS.map((r) =>
			el(
				"tr",
				{},
				r.map((c) => el("td", {}, c)),
			),
		);
		const table = el("table", { class: "matrix" }, [
			el("thead", {}, [
				el("tr", {}, [
					el("th", {}, "Sistema"),
					el("th", {}, "Arquitetura"),
					el("th", {}, "Biblioteca / Syscalls"),
					el("th", {}, "Isolamento e Mitigações"),
				]),
			]),
			el("tbody", {}, rows),
		]);
		return box("almanac-pane", [
			el(
				"p",
				{ class: "muted" },
				"Ordem canônica: Windows => Linux => FreeBSD => OpenBSD => NetBSD => illumos.",
			),
			el("div", { class: "table-wrap" }, [table]),
		]);
	}
	function renderToolsTab() {
		const cards = TOOLS_REF.map(([title, desc]) =>
			box("card", [el("h3", {}, title), el("p", { class: "muted" }, desc)]),
		);
		return box("almanac-pane card-grid", cards);
	}

	function renderIndexTab(tracks, router) {
		const wrap = box("almanac-pane");
		const rows = tracks.map((t) => {
			const openBtn = button(
				t.has_almanac ? "Estudar manual" : "Abrir operação",
				() => {
					router.navigate(
						t.has_almanac
							? `#almanac/manual/${encodeURIComponent(t.id)}`
							: `#lobby/${encodeURIComponent(t.id)}`,
					);
				},
				"btn btn-sm",
			);
			return el("tr", {}, [
				el("td", {}, t.codename || t.id),
				el("td", {}, t.mode === "oneshot" ? "Desafio" : "Trilha"),
				el("td", {}, t.difficulty || "medium"),
				el("td", {}, (t.focus || []).join(", ") || "geral"),
				el("td", {}, [openBtn]),
			]);
		});
		const table = el("table", { class: "matrix" }, [
			el("thead", {}, [
				el("tr", {}, [
					el("th", {}, "Operação"),
					el("th", {}, "Modo"),
					el("th", {}, "Nível"),
					el("th", {}, "Foco"),
					el("th", {}, "Ação"),
				]),
			]),
			el("tbody", {}, rows),
		]);
		wrap.appendChild(el("div", { class: "table-wrap" }, [table]));
		return wrap;
	}

	function renderManualsTab(tracks, initialTrackId) {
		const withAlm = tracks.filter((t) => t.has_almanac);
		if (!withAlm.length) {
			return box("almanac-pane", [
				el("p", { class: "muted" }, "Nenhum manual de operação disponível."),
			]);
		}
		const wrap = box("almanac-pane");
		const filterInput = el("input", {
			type: "search",
			class: "search-input",
			placeholder: "Buscar manual por nome do desafio ou trilha...",
		});
		const select = el("select", {
			class: "select-input",
			"aria-label": "Selecionar manual",
		});
		const chips = box("pill-row");
		const slot = box("manual-slot");

		let active = withAlm.find((t) => t.id === initialTrackId) || withAlm[0];

		function showTrack(track) {
			active = track;
			select.value = track.id;
			chips
				.querySelectorAll(".pill")
				.forEach((p) => p.classList.toggle("active", p.dataset.id === track.id));
			const almanacPanel = window.PolyOpsIntel && window.PolyOpsIntel.almanacPanel;
			if (typeof almanacPanel === "function") {
				slot.replaceChildren(almanacPanel(track, { hideGlobalLink: true }));
			} else {
				slot.replaceChildren(
					el("p", { class: "muted" }, "Painel de manuais indisponível no momento."),
				);
			}
		}

		function populateSelect(q) {
			select.replaceChildren();
			const filtered = withAlm.filter((t) => {
				if (!q) return true;
				const hay =
					`${t.id} ${t.codename || ""} ${t.title || ""} ${(t.focus || []).join(" ")}`.toLowerCase();
				return hay.includes(q);
			});
			const groups = [
				["Desafios", filtered.filter((t) => t.mode === "oneshot")],
				["Trilhas", filtered.filter((t) => t.mode !== "oneshot")],
			];
			groups.forEach(([label, items]) => {
				if (!items.length) return;
				const og = el("optgroup", { label });
				items.forEach((t) => {
					const vols = (t.almanac_volumes || []).length;
					const tag = vols > 1 ? ` (${vols} vols)` : "";
					og.appendChild(
						el("option", { value: t.id }, `${t.codename || t.id}${tag}`),
					);
				});
				select.appendChild(og);
			});
			if (filtered.length && !filtered.some((t) => t.id === active.id)) {
				showTrack(filtered[0]);
			} else if (active) {
				select.value = active.id;
			}
		}

		withAlm.slice(0, 6).forEach((t) => {
			const chip = button(t.codename || t.id, () => showTrack(t), "pill");
			chip.dataset.id = t.id;
			chips.appendChild(chip);
		});
		select.addEventListener("change", () => {
			const picked = withAlm.find((t) => t.id === select.value);
			if (picked) showTrack(picked);
		});
		filterInput.addEventListener("input", () =>
			populateSelect(filterInput.value.trim().toLowerCase()),
		);

		populateSelect("");
		wrap.append(filterInput, chips, select, slot);
		showTrack(active);
		return wrap;
	}

	async function renderAlmanac(root, paramsOrOpts) {
		const store = (paramsOrOpts && paramsOrOpts.store) || window.PolyStore;
		const router = (paramsOrOpts && paramsOrOpts.router) || window.PolyRouter;
		const params = (paramsOrOpts && paramsOrOpts.params) || paramsOrOpts || {};
		let tracks = store.get().tracks || [];
		if (!tracks.length) tracks = await store.loadTracks("all").catch(() => []);
		const term = (params && params.term) || "";
		const manualTrackId = (params && params.manualTrackId) || "";

		const wrap = box("screen-almanac");
		const header = box("screen-header", [
			button("← Menu", () => router.navigate("#menu"), "btn btn-ghost"),
			el("h1", {}, "Almanaque PolyCTF"),
		]);

		const tabs = [
			{
				id: "manuals",
				label: "Manuais de Desafios",
				render: () => renderManualsTab(tracks, manualTrackId),
			},
			{ id: "glossary", label: "Glossário", render: () => renderGlossaryTab(term) },
			{ id: "systems", label: "Sistemas e Mitigações", render: () => renderSystemsTab() },
			{ id: "tools", label: "AttackBox e Ferramentas", render: () => renderToolsTab() },
			{
				id: "index",
				label: "Índice Completo",
				render: () => renderIndexTab(tracks, router),
			},
		];

		const bar = el("div", { class: "tab-bar", role: "tablist" });
		const panel = box("almanac-body");
		const cache = new Map();

		function activate(id) {
			bar.querySelectorAll(".tab-btn").forEach((b) => {
				const on = b.dataset.tab === id;
				b.classList.toggle("active", on);
				b.setAttribute("aria-selected", on ? "true" : "false");
			});
			if (!cache.has(id)) {
				const def = tabs.find((t) => t.id === id);
				if (def) cache.set(id, def.render());
			}
			panel.replaceChildren(cache.get(id));
		}

		tabs.forEach((t) => {
			const b = el(
				"button",
				{ type: "button", class: "tab-btn", role: "tab", "data-tab": t.id },
				t.label,
			);
			b.addEventListener("click", () => activate(t.id));
			bar.appendChild(b);
		});
		bindRovingKeys(bar, ".tab-btn", "horizontal");

		wrap.append(header, bar, panel);
		root.replaceChildren(wrap);
		if (manualTrackId) activate("manuals");
		else if (term) activate("glossary");
		else activate("manuals");
	}

	window.PolyAlmanac = { render: renderAlmanac, renderAlmanac };
})();
