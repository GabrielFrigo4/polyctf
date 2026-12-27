(() => {
	"use strict";

	const { apiGet } = window.PolyAPI;
	const prog = window.PolyProgress || {};
	const LAST_OP_KEY = "polyctf-last-op";
	const THEME_KEY = "polyctf-theme";

	const cache = {
		tracks: {},
		osCatalog: {},
		runtime: { score: 0, solves: [], instances: [], attackbox: null },
	};

	/** Fetch tracks for a mode ("campaign" => non-challenge) and memoize them. */
	async function loadTracks(mode) {
		const key = mode || "all";
		const path = mode === "challenge" ? "/api/tracks?mode=challenge" : "/api/tracks";
		const data = await apiGet(path);
		let list = data.tracks || [];
		if (mode === "campaign") list = list.filter((t) => t.mode !== "challenge");
		cache.osCatalog = Object.assign(cache.osCatalog, data.os_catalog || {});
		cache.tracks[key] = list;
		list.forEach((t) => {
			cache.tracks[t.id] = t;
		});
		return list;
	}

	/** Resolve a single track by id, using cache then the API. */
	async function getTrack(id) {
		if (cache.tracks[id] && cache.tracks[id].levels) return cache.tracks[id];
		const track = await apiGet(`/api/tracks/${encodeURIComponent(id)}`);
		cache.tracks[id] = track;
		return track;
	}

	/** Refresh score, solves, instances and AttackBox from /api/state. */
	async function refreshRuntime() {
		cache.runtime = await apiGet("/api/state");
		return cache.runtime;
	}

	function isSolved(trackId, osId, level) {
		return cache.runtime.solves.some(
			(s) => s.track_id === trackId && s.os_id === osId && s.level === level,
		);
	}

	/** Progress as solved/total (counted per distinct level). */
	function progress(track) {
		const levels = (track.levels || []).map((l) => l.number);
		const solved = levels.filter((n) =>
			cache.runtime.solves.some((s) => s.track_id === track.id && s.level === n),
		);
		return { done: solved.length, total: levels.length };
	}

	function setLastOp(trackId, osId, level) {
		try {
			localStorage.setItem(LAST_OP_KEY, JSON.stringify({ trackId, osId, level }));
		} catch (_) {
			return;
		}
	}

	function getLastOp() {
		try {
			const raw = JSON.parse(localStorage.getItem(LAST_OP_KEY) || "null");
			return raw && raw.trackId && raw.osId && raw.level ? raw : null;
		} catch (_) {
			return null;
		}
	}

	function clearLastOp() {
		localStorage.removeItem(LAST_OP_KEY);
	}

	/** Hash of the operation to resume: last-op key or the first active instance. */
	function resumeHash() {
		const last = getLastOp();
		if (last) return `#op/${last.trackId}/${last.osId}/${last.level}`;
		const inst = (cache.runtime.instances || []).find(
			(i) => i.status === "running" || i.status === "starting",
		);
		return inst ? `#op/${inst.track_id}/${inst.os_id}/1` : null;
	}

	function applyTheme() {
		document.documentElement.setAttribute(
			"data-theme",
			localStorage.getItem(THEME_KEY) || "dark",
		);
	}

	function toggleTheme() {
		const next =
			document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
		localStorage.setItem(THEME_KEY, next);
		applyTheme();
	}

	function get() {
		return {
			tracks: cache.tracks.all || Object.values(cache.tracks).filter((v) => v && v.id),
			progress: {
				total_points: (cache.runtime && cache.runtime.score) || 0,
				solved_count: ((cache.runtime && cache.runtime.solves) || []).length,
			},
			runtime: cache.runtime,
		};
	}

	function loadLastOp() {
		const last = getLastOp();
		if (!last) return null;
		const tr = cache.tracks[last.trackId];
		return {
			id: last.trackId,
			osId: last.osId,
			level: last.level,
			codename: (tr && tr.codename) || last.trackId,
			hash: `#op/${last.trackId}/${last.osId}/${last.level}`,
		};
	}

	async function refreshTracks() {
		cache.tracks = {};
		return loadTracks("all");
	}

	window.PolyStore = {
		cache,
		loadTracks,
		getTrack,
		refreshRuntime,
		isSolved,
		progress,
		setLastOp,
		getLastOp,
		clearLastOp,
		resumeHash,
		applyTheme,
		toggleTheme,
		get,
		loadLastOp,
		refreshTracks,
		playSfx: (name) => (prog.playSfx ? prog.playSfx(name) : undefined),
		getProfile: () => (prog.getProfile ? prog.getProfile(cache.runtime) : null),
		getChecklist: (id) => (prog.getChecklist ? prog.getChecklist(id) : {}),
		setChecklistItem: (id, k, v) =>
			prog.setChecklistItem ? prog.setChecklistItem(id, k, v) : {},
		getFieldNotes: (id) => (prog.getFieldNotes ? prog.getFieldNotes(id) : ""),
		setFieldNotes: (id, txt) => (prog.setFieldNotes ? prog.setFieldNotes(id, txt) : undefined),
	};
})();
