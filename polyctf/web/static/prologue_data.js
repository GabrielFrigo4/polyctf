(() => {
	"use strict";

	const STORAGE_KEY = "polyctf.prologue.done";
	const FLAG = "SUNTZU{conhece_o_terreno_antes_da_batalha}";
	const TOKEN = "ZEN-4242-ARTE";
	const HOME = "/home/recruta";
	const NEXT_HASH = "#lobby/oneshot-ledgermind";

	const dirs = {
		"/": ["home", "srv"],
		"/home": ["recruta"],
		[HOME]: ["briefing.txt"],
		"/srv": ["ledger"],
		"/srv/ledger": ["bin", "pub", "secret", "ledger.conf"],
		"/srv/ledger/bin": ["ledger-agent"],
		"/srv/ledger/pub": ["handoff.txt"],
		"/srv/ledger/secret": ["token"],
	};

	const files = {
		[`${HOME}/briefing.txt`]: {
			mode: "-rw-r--r--",
			owner: "recruta",
			group: "recruta",
			text: [
				"ORDEM DE RECONHECIMENTO — Jornada 0",
				"Alvo: serviço ledger-agent em /srv/ledger.",
				"1) Explore: pwd, ls, cat.  2) Observe o processo: ps, ldd, trace-summary.",
				"3) Entenda a falha: diagnose <causa>.  4) validate <token>, depois submit <flag>.",
			],
		},
		"/srv/ledger/ledger.conf": {
			mode: "-rw-r--r--",
			owner: "root",
			group: "ledger",
			text: [
				"listen = 127.0.0.1:7070",
				"drop_user = ledger",
				"token_file = /srv/ledger/secret/token",
			],
		},
		"/srv/ledger/bin/ledger-agent": {
			mode: "-rwxr-xr-x",
			owner: "root",
			group: "wheel",
			binary: true,
		},
		"/srv/ledger/pub/handoff.txt": {
			mode: "-rw-r--r--",
			owner: "root",
			group: "ledger",
			text: [
				"Nota do operador: o token de validação do turno é " + TOKEN + ".",
				"Use o comando validate para confirmar.",
			],
		},
		"/srv/ledger/secret/token": {
			mode: "-rw-r-----",
			owner: "root",
			group: "ledger",
			denied: true,
		},
	};

	const missions = [
		{
			title: "Reconhecimento",
			goal: "Descubra onde você está e leia o briefing: pwd, ls e cat briefing.txt.",
			needs: ["pwd", "ls", "cat"],
		},
		{
			title: "Processo, libc e syscalls",
			goal: "Inspecione o alvo: ps, ldd /srv/ledger/bin/ledger-agent e trace-summary 412.",
			needs: ["ps", "ldd", "trace"],
		},
		{
			title: "Diagnóstico de permissão",
			goal: "Tente ler /srv/ledger/secret/token, veja ls -l e id, e informe: diagnose grupo | suid | path.",
			needs: ["diagnose"],
		},
		{
			title: "Validação e flag",
			goal: "Leia o handoff em /srv/ledger/pub, rode validate <token> e envie a flag com submit <flag>.",
			needs: ["submit"],
		},
	];

	const out = {
		ps: [
			"  PID USER      COMMAND",
			"    1 root      init",
			"  388 root      sshd: /usr/sbin/sshd",
			"  412 ledger    /srv/ledger/bin/ledger-agent --conf /srv/ledger/ledger.conf",
			"  530 recruta   -sh",
		],
		ldd: [
			"/srv/ledger/bin/ledger-agent:",
			"\tlibc.so.6 => /lib/x86_64-linux-gnu/libc.so.6 (glibc, ptmalloc2)",
			"\tld-linux-x86-64.so.2 => /lib64/ld-linux-x86-64.so.2",
		],
		trace: [
			"trace-summary pid 412 (últimos 5 s)",
			"  openat  /srv/ledger/ledger.conf          = 3",
			"  openat  /srv/ledger/secret/token         = -1 EACCES (Permission denied)",
			"  read    fd 3                              = 78 bytes",
			"  bind    127.0.0.1:7070                    = 0",
			"Leitura: o agente roda como 'ledger'; a libc só repassa o erro do kernel.",
		],
		id: ["uid=1001(recruta) gid=1001(recruta) groups=1001(recruta)"],
		causes: {
			grupo: {
				ok: true,
				text: "Correto: o token é 0640 root:ledger e 'recruta' não pertence ao grupo 'ledger'. Não há bit SUID nem PATH envolvido. A nota do operador (handoff) é o canal legítimo.",
			},
			suid: {
				ok: false,
				text: "Incorreto: o token não é executável e não há bit SUID na cadeia. Releia ls -l e id.",
			},
			path: {
				ok: false,
				text: "Incorreto: nenhum comando relativo é executado aqui. O erro vem de modo e grupo. Releia ls -l e id.",
			},
		},
	};

	window.PolyPrologueData = {
		STORAGE_KEY,
		FLAG,
		TOKEN,
		HOME,
		NEXT_HASH,
		dirs,
		files,
		missions,
		out,
	};
})();
