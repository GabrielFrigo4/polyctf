(() => {
	"use strict";

	const CHECKLIST_PREFIX = "polyctf-check-";
	const NOTES_PREFIX = "polyctf-notes-";
	const LAST_RANK_KEY = "polyctf-last-rank";

	const RANKS = [
		{ id: "recruta", title: "Recruta", minScore: 0 },
		{ id: "observador", title: "Observador", minScore: 50 },
		{ id: "operador", title: "Operador", minScore: 150 },
		{ id: "analista", title: "Analista de Campo", minScore: 300 },
		{ id: "especialista", title: "Especialista Multi-SO", minScore: 550 },
		{ id: "estrategista", title: "Estrategista de Sistemas", minScore: 850 },
		{ id: "arquiteto", title: "Arquiteto Soberano", minScore: 1200 },
		{ id: "lenda", title: "Lenda Poliglota", minScore: 2000 },
	];

	function playSfx(name) {
		const sfx = window.PolySFX;
		if (!sfx) return;
		try {
			if (typeof sfx[name] === "function") sfx[name]();
			else if (typeof sfx.play === "function") sfx.play(name);
		} catch (_) {
			/* ignore audio errors in headless or blocked autoplay contexts */
		}
	}

	function computeRank(score) {
		const pts = Number(score) || 0;
		let current = RANKS[0];
		let next = null;
		for (let i = 0; i < RANKS.length; i += 1) {
			if (pts >= RANKS[i].minScore) current = RANKS[i];
			else {
				next = RANKS[i];
				break;
			}
		}
		return {
			id: current.id,
			title: current.title,
			minScore: current.minScore,
			nextTitle: next ? next.title : null,
			nextMinScore: next ? next.minScore : null,
		};
	}

	function computeMedals(runtime) {
		const rt = runtime || {};
		const solves = Array.isArray(rt.solves) ? rt.solves : [];
		const score = Number(rt.score) || 0;
		const uniqueOses = new Set(solves.map((s) => s.os_id).filter(Boolean));
		const uniqueTracks = new Set(solves.map((s) => s.track_id).filter(Boolean));
		return [
			{
				id: "first-flag",
				title: "Primeira Captura",
				desc: "Resolveu o primeiro nível.",
				unlocked: solves.length >= 1,
			},
			{
				id: "poly-os",
				title: "Poliglota UNIX",
				desc: "Resolveu níveis em 2+ sistemas operacionais.",
				unlocked: uniqueOses.size >= 2,
			},
			{
				id: "multi-track",
				title: "Veterano de Campo",
				desc: "Avançou em 2+ operações diferentes.",
				unlocked: uniqueTracks.size >= 2,
			},
			{
				id: "openbsd-iron",
				title: "Escudo de Ferro",
				desc: "Capturou uma flag em OpenBSD.",
				unlocked: uniqueOses.has("openbsd"),
			},
			{
				id: "credits-500",
				title: "Cofre de Créditos",
				desc: "Acumulou 500+ créditos operacionais.",
				unlocked: score >= 500,
			},
		];
	}

	function getProfile(runtime) {
		const rt = runtime || {};
		const credits = Number(rt.score) || 0;
		const rank = computeRank(credits);
		const medals = computeMedals(rt);
		try {
			const prev = localStorage.getItem(LAST_RANK_KEY);
			if (prev && prev !== rank.id) playSfx("rankUp");
			localStorage.setItem(LAST_RANK_KEY, rank.id);
		} catch (_) {
			/* ignore storage errors */
		}
		return {
			credits,
			rank,
			medals,
			unlockedCount: medals.filter((m) => m.unlocked).length,
		};
	}

	function getChecklist(trackId) {
		try {
			const raw = JSON.parse(localStorage.getItem(`${CHECKLIST_PREFIX}${trackId}`) || "{}");
			return raw && typeof raw === "object" ? raw : {};
		} catch (_) {
			return {};
		}
	}

	function setChecklistItem(trackId, key, checked) {
		const state = getChecklist(trackId);
		state[key] = Boolean(checked);
		try {
			localStorage.setItem(`${CHECKLIST_PREFIX}${trackId}`, JSON.stringify(state));
		} catch (_) {
			/* ignore storage errors */
		}
		return state;
	}

	function getFieldNotes(trackId) {
		try {
			return localStorage.getItem(`${NOTES_PREFIX}${trackId}`) || "";
		} catch (_) {
			return "";
		}
	}

	function setFieldNotes(trackId, text) {
		try {
			localStorage.setItem(`${NOTES_PREFIX}${trackId}`, String(text || ""));
		} catch (_) {
			/* ignore storage errors */
		}
	}

	function collectCustomAchievements(tracks) {
		const items = [];
		(Array.isArray(tracks) ? tracks : []).forEach((tr) => {
			if (!tr || !Array.isArray(tr.achievements)) return;
			tr.achievements.forEach((ach) => {
				if (!ach || !ach.id) return;
				items.push({
					id: `${tr.id}:${ach.id}`,
					title: ach.title || ach.id,
					desc: ach.description || "",
					badge: ach.badge || "star",
					kind: ach.kind || "track",
					trackId: tr.id,
					trackName: tr.codename || tr.id,
					source: "track",
					unlocked: false,
				});
			});
		});
		return items;
	}

	window.PolyProgress = {
		RANKS,
		playSfx,
		computeRank,
		computeMedals,
		collectCustomAchievements,
		getProfile,
		getChecklist,
		setChecklistItem,
		getFieldNotes,
		setFieldNotes,
	};
})();
