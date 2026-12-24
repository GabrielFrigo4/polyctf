(() => {
	"use strict";

	const { node: N, col, register } = window.PolyAcademyData;

	register({
		id: "m4",
		svgId: "svg-m4-security",
		title: "Permissões, Sandboxing & PrivSep",
		summary:
			"Da permissão clássica à separação de privilégios, e por que o realismo importa.",
		nodes: [].concat(
			col(
				20,
				"dac",
				["DAC", "dono decide"],
				"Controle discricionário: o dono do arquivo define quem acessa. É a base de todos os Unix.",
				[
					[
						"u/g/o + rwx",
						"modos 0644, 0750",
						"Três classes (dono, grupo, outros) e três bits. O erro comum é conceder acesso demais a grupo ou outros.",
					],
					[
						"SUID, SGID, Sticky",
						"bits especiais",
						"SUID/SGID executam com o dono ou grupo do arquivo. Sticky em /tmp impede apagar arquivos alheios.",
					],
					[
						"nosuid em /home /tmp /var",
						"OpenBSD",
						"No OpenBSD essas partições montam com nosuid, e o SUID só vale onde a base o instala.",
					],
				],
			),
			col(
				235,
				"mac",
				["MAC", "política central"],
				"Controle obrigatório: uma política do sistema vale mesmo contra o dono do arquivo ou o root.",
				[
					[
						"SELinux",
						"rótulos e tipos",
						"Rotula processos e objetos e aplica uma política de tipos. Um serviço comprometido fica preso ao seu domínio.",
					],
					[
						"AppArmor",
						"perfis por caminho",
						"Perfis por executável baseados em caminhos. Mais simples de escrever que o SELinux.",
					],
					[
						"FreeBSD MAC",
						"módulos de política",
						"Framework MAC do FreeBSD com módulos carregáveis, como mac_bsdextended e mac_portacl.",
					],
				],
			),
			col(
				450,
				"cap",
				["Capabilities & Sandbox", "privilégio mínimo"],
				"Divide o poder do root em partes e restringe o que um processo pode chamar. O processo abre mão de poderes.",
				[
					[
						"Linux caps, seccomp",
						"CAP_*, filtros BPF",
						"Capabilities dividem o root (CAP_NET_BIND_SERVICE...). O seccomp filtra syscalls permitidas por processo.",
					],
					[
						"FreeBSD Capsicum",
						"modo de capacidades",
						"Após cap_enter() o processo só opera sobre descritores já abertos, sem abrir novos caminhos globais.",
					],
					[
						"OpenBSD pledge + unveil",
						"promessas e caminhos",
						"pledge(2) limita classes de syscalls e unveil(2) limita o sistema de arquivos visível. Violar mata o processo.",
					],
					[
						"illumos privileges, RBAC",
						"privileges(7)",
						"Privilégios finos por processo (privileges(7)) e perfis de papéis RBAC no lugar do root onipotente.",
					],
				],
			),
			col(
				665,
				"priv",
				["Privilege Separation", "monitor + worker"],
				"Divide o programa em partes: uma pequena privilegiada e outra exposta, sem privilégio. É o modelo do OpenSSH.",
				[
					[
						"Monitor privilegiado",
						"pequeno e auditável",
						"Mantém os privilégios e faz só operações sensíveis. Quanto menor, melhor para auditar.",
					],
					[
						"IPC estrito",
						"protocolo mínimo",
						"O canal entre as partes aceita poucas mensagens validadas. Ele passa a ser a superfície de ataque.",
					],
					[
						"Worker isolado",
						"lida com a rede",
						"Processa entrada não confiável sem privilégios e em sandbox. Se cair, o atacante ainda não é root.",
					],
				],
			),
			[
				N(
					"real",
					[20, 292, 840, 66],
					"Realismo PolyCTF",
					"falhas de produção, não clichês",
					"Sem clichês como chmod +s /usr/bin/python3. Falhas reais: capabilities em excesso, wrapper SUID em C com PATH/PYTHONPATH, doas.conf com keepenv ou sem args, scripts graváveis.",
					"real",
				),
			],
		),
		edges: [
			["dac", "mac"],
			["mac", "cap"],
			["cap", "priv"],
		],
	});
})();
