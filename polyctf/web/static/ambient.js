(() => {
	"use strict";

	const KEY_MUTED = "polyctf_amb_muted";
	const KEY_VOL = "polyctf_amb_vol";
	const SCALE = [220, 261.63, 293.66, 329.63, 392, 440, 523.25, 587.33];

	let ctx = null;
	let master = null;
	let filter = null;
	let padOscA = null;
	let padOscB = null;
	let arpTimer = null;
	let step = 0;
	let muted = false;
	let volume = 0.18;
	let running = false;
	let gestureArmed = false;

	function loadPrefs() {
		try {
			const m = localStorage.getItem(KEY_MUTED);
			if (m === "0" || m === "false") muted = false;
			else if (m === "1" || m === "true") muted = true;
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

	function ensureGraph() {
		const AudioCtor = window.AudioContext || window.webkitAudioContext;
		if (!AudioCtor) return false;
		if (!ctx) {
			ctx = new AudioCtor();
			master = ctx.createGain();
			master.gain.value = 0;
			filter = ctx.createBiquadFilter();
			filter.type = "lowpass";
			filter.frequency.value = 520;
			filter.Q.value = 1.4;
			filter.connect(master);
			master.connect(ctx.destination);

			padOscA = ctx.createOscillator();
			padOscB = ctx.createOscillator();
			const padGain = ctx.createGain();
			padGain.gain.value = 0.16;
			padOscA.type = "sine";
			padOscB.type = "triangle";
			padOscA.frequency.value = 110;
			padOscB.frequency.value = 164.81;
			padOscA.connect(padGain);
			padOscB.connect(padGain);
			padGain.connect(filter);
			padOscA.start();
			padOscB.start();
		}
		return true;
	}

	function playArpNote() {
		if (!ctx || !filter || !running || muted || document.hidden) return;
		const pattern = [0, 2, 4, 3, 5, 4, 1, 2];
		const freq = SCALE[pattern[step % pattern.length]];
		step += 1;
		const t = ctx.currentTime;
		const osc = ctx.createOscillator();
		const g = ctx.createGain();
		osc.type = "triangle";
		osc.frequency.setValueAtTime(freq, t);
		g.gain.setValueAtTime(0.0001, t);
		g.gain.linearRampToValueAtTime(0.085, t + 0.08);
		g.gain.exponentialRampToValueAtTime(0.0001, t + 1.35);
		osc.connect(g);
		g.connect(filter);
		osc.start(t);
		osc.stop(t + 1.4);
	}

	function applyGain() {
		if (!ctx || !master) return;
		const target = running && !muted && !document.hidden ? volume : 0;
		const t = ctx.currentTime;
		master.gain.cancelScheduledValues(t);
		master.gain.setTargetAtTime(target, t, 0.25);
	}

	function startEngine() {
		try {
			if (!ensureGraph()) return;
			running = true;
			if (ctx.state === "suspended" && !document.hidden) {
				ctx.resume().catch(() => {});
			}
			if (!arpTimer) {
				playArpNote();
				arpTimer = window.setInterval(playArpNote, 1650);
			}
			applyGain();
		} catch (_) {}
	}

	function stopEngine() {
		running = false;
		if (arpTimer) {
			window.clearInterval(arpTimer);
			arpTimer = null;
		}
		applyGain();
	}

	function setMuted(next) {
		muted = Boolean(next);
		savePrefs();
		if (muted) stopEngine();
		else startEngine();
	}

	function toggle() {
		setMuted(!muted);
		return getState();
	}

	function setVolume(next) {
		const v = Number(next);
		if (Number.isFinite(v)) {
			volume = Math.max(0, Math.min(1, v));
			savePrefs();
			applyGain();
		}
	}

	function isPlaying() {
		return Boolean(running && !muted && !document.hidden);
	}

	function start() {
		setMuted(false);
		return isPlaying();
	}

	function stop() {
		setMuted(true);
		return isPlaying();
	}

	function getVolume() {
		return volume;
	}

	function getState() {
		return { muted, volume, running: isPlaying() };
	}

	function armAutoStart(onStarted) {
		if (gestureArmed || muted) return;
		gestureArmed = true;
		const unlock = () => {
			if (!muted && !running) startEngine();
			if (typeof onStarted === "function") onStarted();
			document.removeEventListener("pointerdown", unlock);
			document.removeEventListener("keydown", unlock);
		};
		document.addEventListener("pointerdown", unlock, { passive: true });
		document.addEventListener("keydown", unlock, { passive: true });
	}

	document.addEventListener("visibilitychange", () => {
		if (!ctx) return;
		if (document.hidden) {
			applyGain();
			if (ctx.state === "running") ctx.suspend().catch(() => {});
		} else if (!muted && running) {
			ctx.resume().catch(() => {});
			applyGain();
		}
	});

	loadPrefs();

	window.PolyAmbient = {
		toggle,
		start,
		stop,
		isPlaying,
		setMuted,
		setVolume,
		getVolume,
		getState,
		armAutoStart,
	};
})();
