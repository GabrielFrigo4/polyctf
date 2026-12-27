(() => {
	"use strict";

	const KEY_MUTED = "polyctf_sfx_muted";
	const KEY_VOL = "polyctf_sfx_vol";

	let ctx = null;
	let muted = false;
	let volume = 0.35;

	function loadPrefs() {
		try {
			const m = localStorage.getItem(KEY_MUTED);
			if (m === "1" || m === "true") muted = true;
			else if (m === "0" || m === "false") muted = false;
			const v = parseFloat(localStorage.getItem(KEY_VOL));
			if (Number.isFinite(v)) volume = Math.max(0, Math.min(1, v));
		} catch (_) {}
	}

	function savePrefs() {
		try {
			localStorage.setItem(KEY_MUTED, muted ? "1" : "0");
			localStorage.setItem(KEY_VOL, String(Math.round(volume * 100) / 100));
		} catch (_) {}
	}

	function getCtx() {
		if (muted || volume <= 0) return null;
		const AudioCtor = window.AudioContext || window.webkitAudioContext;
		if (!AudioCtor) return null;
		try {
			if (!ctx) ctx = new AudioCtor();
			if (ctx.state === "suspended") ctx.resume().catch(() => {});
			return ctx;
		} catch (_) {
			return null;
		}
	}

	function tone(ac, freq, start, dur, type, gainPeak, endFreq) {
		const osc = ac.createOscillator();
		const g = ac.createGain();
		osc.type = type || "triangle";
		osc.frequency.setValueAtTime(freq, start);
		if (endFreq && endFreq !== freq) {
			osc.frequency.exponentialRampToValueAtTime(Math.max(20, endFreq), start + dur);
		}
		const peak = Math.max(0.0005, gainPeak * volume);
		g.gain.setValueAtTime(0.0001, start);
		g.gain.linearRampToValueAtTime(peak, start + Math.min(0.012, dur * 0.25));
		g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
		osc.connect(g);
		g.connect(ac.destination);
		osc.start(start);
		osc.stop(start + dur + 0.02);
	}

	function safePlay(fn) {
		try {
			const ac = getCtx();
			if (ac) fn(ac, ac.currentTime);
		} catch (_) {}
	}

	function click() {
		safePlay((ac, t) => {
			tone(ac, 680, t, 0.045, "triangle", 0.22, 420);
		});
	}

	function stamp() {
		safePlay((ac, t) => {
			tone(ac, 145, t, 0.09, "square", 0.26, 52);
			tone(ac, 90, t + 0.01, 0.12, "sine", 0.34, 42);
		});
	}

	function folderOpen() {
		safePlay((ac, t) => {
			tone(ac, 260, t, 0.07, "sine", 0.16, 420);
			tone(ac, 410, t + 0.045, 0.09, "triangle", 0.14, 520);
		});
	}

	function flagCapture() {
		safePlay((ac, t) => {
			tone(ac, 440, t, 0.11, "triangle", 0.24, 440);
			tone(ac, 554.37, t + 0.08, 0.12, "triangle", 0.24, 554.37);
			tone(ac, 659.25, t + 0.16, 0.16, "triangle", 0.26, 659.25);
			tone(ac, 880, t + 0.24, 0.26, "sine", 0.28, 880);
		});
	}

	function rankUp() {
		safePlay((ac, t) => {
			const notes = [392, 493.88, 587.33, 783.99, 987.77];
			notes.forEach((f, idx) => {
				tone(ac, f, t + idx * 0.07, 0.22, "triangle", 0.2, f);
			});
		});
	}

	function error() {
		safePlay((ac, t) => {
			tone(ac, 220, t, 0.12, "sawtooth", 0.16, 170);
			tone(ac, 155, t + 0.09, 0.16, "sawtooth", 0.14, 110);
		});
	}

	function setMuted(next) {
		muted = Boolean(next);
		savePrefs();
	}

	function setVolume(next) {
		const v = Number(next);
		if (Number.isFinite(v)) {
			volume = Math.max(0, Math.min(1, v));
			savePrefs();
		}
	}

	function isMuted() {
		return muted;
	}

	function getVolume() {
		return volume;
	}

	function toggleMute() {
		setMuted(!muted);
		return muted;
	}

	function getState() {
		return { muted, volume };
	}

	loadPrefs();

	window.PolySFX = {
		click,
		stamp,
		folderOpen,
		flagCapture,
		rankUp,
		error,
		setMuted,
		toggleMute,
		isMuted,
		setVolume,
		getVolume,
		getState,
	};
})();
