(() => {
	"use strict";

	const { el, box, button, apiGet } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	const OS_BRAND = Object.freeze({
		freebsd: "#ab2b28", openbsd: "#e2b842", netbsd: "#f26711",
		debian: "#d70a53", ubuntu: "#e95420", devuan: "#5c6f7a",
		alpine: "#0d597f", arch: "#1793d1", artix: "#10a0cc",
		rocky: "#10b981", almalinux: "#00a3e0", omnios: "#f59e0b",
		illumos: "#f59e0b", windows: "#00a4ef", kali: "#367bf0",
	});

	function osBrandColor(osId) {
		return OS_BRAND[String(osId || "").toLowerCase()] || "#38bdf8";
	}

	function applyTheme(node, osId) {
		const color = osBrandColor(osId);
		node.style.setProperty("--theme-accent", color);
		node.style.setProperty("--theme-glow", color);
	}

	function isHardcore(store, osId) {
		const meta = (store.cache.osCatalog && store.cache.osCatalog[osId]) || {};
		return osId === "openbsd" || Boolean(meta.hardcore);
	}

	function osDisplayName(store, osId) {
		const meta = (store.cache.osCatalog && store.cache.osCatalog[osId]) || {};
		const raw = String(meta.display_name || osId);
		return raw.replace(/\s*\([^)]*\)\s*/g, " ").replace(/\s+/g, " ").trim() || osId;
	}

	function osMeta(store, osId) {
		return (store.cache.osCatalog && store.cache.osCatalog[osId]) || {};
	}

	function iconOrFallback(name, fallbackText) {
		const node = window.PolyIcons && window.PolyIcons.svg ? window.PolyIcons.svg(name, 16) : null;
		return node || document.createTextNode(fallbackText);
	}

	function osIconEl(osId, size) {
		const sz = size || 22;
		if (window.PolyOSIcons && typeof window.PolyOSIcons.renderOsIcon === "function") {
			const node = window.PolyOSIcons.renderOsIcon(osId, sz);
			if (node) return node;
		}
		const img = el("img", { src: `/os_icons/${encodeURIComponent(osId)}.svg`, alt: osId, class: "os-icon-sm", width: sz, height: sz, loading: "lazy" });
		img.addEventListener("error", () => { img.hidden = true; });
		return img;
	}

	function buildLobbyStamp(track, osId) {
		if (window.PolyOpsIntel && typeof window.PolyOpsIntel.computeStamp === "function") {
			const st = window.PolyOpsIntel.computeStamp(track, osId);
			return el("span", { class: `binder-stamp ${st.cls}`, "data-stamp": st.label }, st.label);
		}
		return el("span", { class: "binder-stamp stamp-secret", "data-stamp": "CONFIDENCIAL" }, "CONFIDENCIAL");
	}

	function hostNotice(track, host) {
		if (track.host_os && track.host_os !== "any" && host && track.host_os !== host) {
			return `Esta trilha exige host ${track.host_os}; seu host detectado é ${host}.`;
		}
		if (track.runtime && track.runtime !== "qemu") {
			return `Runtime ${track.runtime}: containers de sistema exigem host compatível.`;
		}
		return "";
	}

	function constraintsBar(track) {
		const cons = (track.target && track.target.constraints) || {};
		const rtMap = (window.PolySelectData && window.PolySelectData.RUNTIME_LABELS) || {};
		const rtKey = String(track.runtime || "qemu").toLowerCase();
		const chips = [el("span", { class: "pill pill-muted", title: `Runtime: ${rtKey}` }, rtMap[rtKey] || (rtKey === "qemu" ? "VM Nativa" : "Container"))];
		(cons.families || []).filter((f) => f && String(f).toLowerCase() !== "any").forEach((fam) => {
			chips.push(el("span", { class: "pill pill-muted" }, String(fam).toUpperCase()));
		});
		if (cons.init && String(cons.init).toLowerCase() !== "any") chips.push(el("span", { class: "pill pill-muted" }, String(cons.init)));
		if (cons.min_isa && String(cons.min_isa).toLowerCase() !== "any") { const isaLbl = (window.PolySelectData && window.PolySelectData.formatIsa) ? window.PolySelectData.formatIsa(cons.min_isa) : String(cons.min_isa); chips.push(el("span", { class: "pill pill-ok", title: `ISA mínima: ${isaLbl}` }, isaLbl)); }
		if (track.host_os && String(track.host_os).toLowerCase() !== "any") chips.push(el("span", { class: "pill pill-warn", title: `Host: ${track.host_os}` }, String(track.host_os)));
		return box("div", { class: "badge-row" }, ...chips);
	}

	function osCard(store, osId, selected, onPick) {
		const meta = osMeta(store, osId);
		const label = osDisplayName(store, osId);
		const card = button("", `os-card-rich${selected ? " is-selected" : ""}`, () => onPick(osId), {
			"aria-pressed": selected ? "true" : "false",
			"data-os": osId,
		});
		card.style.setProperty("--os-brand", osBrandColor(osId));
		const hard = isHardcore(store, osId);
		const chips = box(
			"div",
			{ class: "os-chip-row" },
			el("span", { class: "os-micro-chip" }, meta.arch || "x86_64"),
			el("span", { class: `os-micro-chip${hard ? " is-hard" : ""}` }, hard ? "Extremo" : "Padrão"),
		);
		card.append(box("div", { class: "os-card-top" }, osIconEl(osId, 24), el("strong", null, label)), chips);
		return card;
	}

	function missionTrail(track, pick, onSelectLevel) {
		const levels = track.levels || [];
		const row = el("div", { class: "mission-trail", role: "tablist", "aria-label": "Fases da trilha" });
		levels.forEach((lvl, idx) => {
			const active = lvl.number === pick.level;
			const node = button("", `trail-node${active ? " is-active" : ""}`, () => onSelectLevel(lvl.number), {
				role: "tab",
				"aria-selected": active ? "true" : "false",
			});
			node.append(
				el("span", { class: "trail-dot" }, `L${lvl.number}`),
				el("strong", { class: "trail-title" }, lvl.title || `Fase ${lvl.number}`),
				el("small", { class: "muted" }, lvl.points ? `${lvl.points} pts` : `Etapa ${idx + 1}`),
			);
			row.append(node);
		});
		return box("section", { class: "card trail-card" }, el("h2", null, "Trilha de Missão"), row);
	}

	function leaksList(track) {
		const files = track.leak_files || [];
		if (!files.length) return null;
		const ul = el("ul", { class: "leak-list" });
		files.forEach((f) => {
			ul.append(box("li", null, el("a", {
				href: `/api/leaks/${encodeURIComponent(track.id)}/${encodeURIComponent(f)}`,
				download: f,
				rel: "noopener noreferrer",
			}, f)));
		});
		return box("section", { class: "card" }, el("h2", null, "Evidências"), ul);
	}

	async function dossierCard(track) {
		const toolbarSlot = el("div", { class: "dossier-toolbar-slot" });
		const head = box("div", { class: "row-between dossier-head" }, el("h2", null, "Dossiê"), toolbarSlot);
		const card = box("section", { class: "card binder-shell" }, head);
		if (!track.has_dossier) {
			card.append(el("p", { class: "muted" }, "Sem dossiê para esta operação."));
			return card;
		}
		try {
			const data = await apiGet(`/api/dossier/${encodeURIComponent(track.id)}`);
			const content = data.content || "";
			if (window.PolyMD && typeof window.PolyMD.createDocView === "function") {
				card.append(window.PolyMD.createDocView(content, { emptyText: "Dossiê vazio.", initialMode: "formatted", toolbarSlot }));
			} else {
				card.append(el("pre", { class: "doc" }, content || "Dossiê vazio."));
			}
		} catch (err) {
			card.append(el("p", { class: "muted" }, err.message));
		}
		return card;
	}

	async function renderLobby(container, params) {
		const store = window.PolyStore;
		const track = await store.getTrack(params.trackId);
		const doctor = await apiGet("/api/doctor").catch(() => ({}));
		const oses = track.supported_oses && track.supported_oses.length
			? track.supported_oses
			: Object.keys(store.cache.osCatalog);
		const isChallenge = track.mode === "challenge";
		const pick = { os: oses.includes(track.primary_os) ? track.primary_os : oses[0], level: 1 };
		const screenEl = box("section", { class: `screen screen-lobby ${isChallenge ? "is-challenge" : "is-campaign"}` });
		applyTheme(screenEl, pick.os);

		const picker = el("div", { class: "os-grid-rich", role: "group", "aria-label": "SO alvo" });
		const startBtn = button("", "btn-primary btn-start", () => navigate(`#op/${track.id}/${pick.os}/${pick.level}`));
		const stampSlot = box("div", { class: "lobby-stamp-slot" });
		const trailSlot = box("div", { class: "lobby-trail-slot" });

		const syncLobby = () => {
			applyTheme(screenEl, pick.os);
			picker.replaceChildren(...oses.map((id) => osCard(store, id, id === pick.os, (v) => { pick.os = v; syncLobby(); })));
			const friendly = osDisplayName(store, pick.os);
			startBtn.textContent = isChallenge
				? `Lançar Operação · ${friendly}`
				: `Iniciar L${pick.level} · ${friendly}`;
			stampSlot.replaceChildren(buildLobbyStamp(track, pick.os));
			if (!isChallenge && (track.levels || []).length) {
				trailSlot.replaceChildren(missionTrail(track, pick, (lvl) => { pick.level = lvl; syncLobby(); }));
			}
		};
		syncLobby();

		const backBtn = button("", "btn-ghost", () => navigate(isChallenge ? "#select/challenge" : "#select/campaign"));
		backBtn.append(iconOrFallback("arrowLeft", "←"), document.createTextNode(" Voltar"));
		const coverImg = el("img", { src: `/api/tracks/${encodeURIComponent(track.id)}/cover.svg`, alt: "", class: "lobby-hero-cover" });
		coverImg.addEventListener("error", () => { coverImg.hidden = true; });
		const prog = store.progress(track);
		const modeLabel = isChallenge ? (track.difficulty === "sandbox" ? "SANDBOX" : "DESAFIO · CASO ÚNICO") : "TRILHA MULTI-FASE";
		const hero = box(
			"header",
			{ class: `lobby-hero ${isChallenge ? "lobby-hero-challenge" : "lobby-hero-campaign"}` },
			coverImg,
			box(
				"div",
				{ class: "lobby-hero-body" },
				box("div", { class: "row-between wrap" }, backBtn, stampSlot),
				box("div", { class: "row wrap" }, el("span", { class: "select-mode-seal" }, modeLabel), el("span", { class: "pill pill-muted" }, `${prog.done}/${prog.total} níveis`)),
				el("h1", null, track.codename),
				el("p", { class: "muted" }, track.summary),
			),
		);

		const notice = hostNotice(track, doctor.host_os);
		const choose = box(
			"section",
			{ class: "card lobby-choose" },
			el("h2", null, isChallenge ? "Briefing & Alvo" : "Escolha o SO alvo"),
			constraintsBar(track),
			picker,
			notice ? el("p", { class: "notice", role: "note" }, notice) : null,
			box("div", { class: "row" }, startBtn),
		);
		const dossier = await dossierCard(track);
		const leaks = leaksList(track);
		const body = box("div", { class: isChallenge ? "ops-brief-grid" : "lobby-grid" },
			box("div", { class: "lobby-main" }, ...[choose, leaks].filter(Boolean)),
			box("div", { class: "lobby-side" }, dossier),
		);
		const showTrail = !isChallenge && (track.levels || []).length;
		screenEl.append(...[hero, showTrail ? trailSlot : null, body].filter(Boolean));
		container.append(screenEl);
	}

	window.PolyLobby = { render: renderLobby, osBrandColor };
})();
