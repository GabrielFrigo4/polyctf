.POSIX:
.SILENT:
# template:sync

MAKEFLAGS += --no-print-directory -s

# template:sync:local:start header
# ----------------------------------------------------------------
# Makefile: PolyCTF
# ----------------------------------------------------------------
# template:sync:local:end header

PYTHON          ?= python3
PY_ENV           = PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHON_LAZY_IMPORTS=all
PY               = $(PY_ENV) $(PYTHON) -B
TASKS            = $(PY) .scripts/tasks
UI               = sh .scripts/ui.sh
DOCTEST_OPTIONAL = if [ "$$($(TASKS) check-py 2> "/dev/null" || true)" = "ok" ]; then $(TASKS) doctest; else $(UI) info "Python 3.11+ ausente; pulando doctests."; fi

LOCAL_PHONY      =
ACTIONS_REPOS    = .
HOOKS_REPOS      = .
PRETTIER_REPOS   = .
CLEAN_ARGS       =
CLEAN_SUBDIRS    =
FORMAT_DEPS      =

# template:sync:local:start vars
APP             ?= PolyCTF
VERSION         != cat VERSION 2> "/dev/null" || echo "0.1.0-dev"
CLEAN_ARGS       = --dir bin --dir build --dir dist
LOCAL_PHONY      = dev doctor play web status stop build check test audit ci
# template:sync:local:end vars

.PHONY: help hooks format prettier lint lint-format doctest clean actions actions-audit actions-logs actions-logs-all actions-rerun actions-cancel $(LOCAL_PHONY)

### ================================
### HELP & DOCUMENTATION
### ================================
# template:sync:local:start help
help:
	. ./.scripts/ui.sh; \
	_ui_help_header "$(APP) — Catálogo Canônico de Comandos" "(v$(VERSION))"; \
	_ui_help_sec "Setup & Ganchos:"; \
	_ui_help_cmd "hooks"            "Configura e aplica permissões canônicas em .githooks"; \
	_ui_help_sec "Ciclo de Desenvolvimento:"; \
	_ui_help_cmd "doctor"           "Diagnostica QEMU, acelerador de hardware e ferramentas locais"; \
	_ui_help_cmd "play"             "Inicia a Web UI em segundo plano e abre o navegador"; \
	_ui_help_cmd "web"              "Inicia a Web UI local do PolyCTF em 127.0.0.1:7331"; \
	_ui_help_cmd "dev"              "Alias para web (servidor local de desenvolvimento)"; \
	_ui_help_cmd "status"           "Verifica se o servidor local da Web UI está ativo"; \
	_ui_help_cmd "stop"             "Encerra o servidor em segundo plano da Web UI"; \
	_ui_help_cmd "build"            "Compila o alvo C11 da trilha piloto para validacao local"; \
	_ui_help_sec "Qualidade & Validação:"; \
	_ui_help_cmd "check"            "Valida sintaxe shell, Python e compilacao da trilha piloto"; \
	_ui_help_cmd "test"             "Executa a suíte automatizada de testes locais"; \
	_ui_help_cmd "doctest"          "Executa doctests Python filtrados via AST"; \
	_ui_help_cmd "audit"            "Executa a suíte canônica de auditoria estática"; \
	_ui_help_cmd "format"           "Formata código-fonte e documentações"; \
	_ui_help_cmd "prettier"         "Formata arquivos suportados com Prettier"; \
	_ui_help_cmd "lint"             "Valida formatação com Prettier sem modificar arquivos"; \
	_ui_help_cmd "lint-format"      "Alias para lint (verificação Prettier)"; \
	_ui_help_cmd "ci"               "Executa pipeline local completa (check test audit lint)"; \
	_ui_help_sec "CI/CD & GitHub Actions:"; \
	_ui_help_cmd "actions"          "Resumo enxuto dos últimos runs de CI/CD (via gh)"; \
	_ui_help_cmd "actions-audit"    "Auditoria estruturada de CI/CD (jobs, falhas e sinais)"; \
	_ui_help_cmd "actions-logs"     "Exibe logs de falha dos últimos runs (via gh)"; \
	_ui_help_cmd "actions-logs-all" "Exibe log completo de todos os últimos runs (via gh)"; \
	_ui_help_cmd "actions-rerun"    "Re-executa apenas jobs falhos/cancelados"; \
	_ui_help_cmd "actions-cancel"   "Cancela todos os runs ativos/travados"; \
	_ui_help_sec "Manutenção & Limpeza:"; \
	_ui_help_cmd "clean"            "Remove artefatos de build, caches e ambientes virtuais (.venv)"; \
	printf '\n'
# template:sync:local:end help

### ================================
### SHARED TASKS & HOOKS
### ================================
hooks:
	$(TASKS) hooks $(HOOKS_REPOS)

doctest:
	$(TASKS) doctest

format: $(FORMAT_DEPS) prettier

prettier:
	$(TASKS) prettier $(PRETTIER_REPOS)

lint:
	$(TASKS) prettier --check $(PRETTIER_REPOS)

lint-format: lint

clean:
	for _r in $(CLEAN_SUBDIRS) ""; do \
		if [ -n "$$_r" ] && [ -e "$$_r/Makefile" ]; then \
			(cd "$$_r" && $(MAKE) clean) 2> "/dev/null" || true; \
		fi; \
	done
	$(TASKS) clean $(CLEAN_ARGS)

### ================================
### GITHUB ACTIONS CLI
### ================================
actions:
	$(TASKS) actions summary $(ACTIONS_REPOS)

actions-audit:
	$(TASKS) actions audit $(ACTIONS_REPOS)

actions-logs:
	$(TASKS) actions logs-failed $(ACTIONS_REPOS)

actions-logs-all:
	$(TASKS) actions logs-all $(ACTIONS_REPOS)

actions-rerun:
	$(TASKS) actions rerun $(ACTIONS_REPOS)

actions-cancel:
	$(TASKS) actions cancel $(ACTIONS_REPOS)

# template:sync:local:start local
### ================================
### BUILD & RUN
### ================================
doctor:
	$(PY) -m polyctf doctor

play:
	$(PY) -m polyctf play

web:
	$(PY) -m polyctf web

dev: web

status:
	$(PY) -m polyctf web --status

stop:
	$(PY) -m polyctf web --stop

build:
	$(UI) step "Compilando alvo C11 de verificacao (tracks/pilot-01/level3_bin)..."
	mkdir -p bin
	if command -v cc > "/dev/null" 2>&1; then \
		cc -std=c11 -O0 -Wall -Wextra -o bin/meridian_svc tracks/pilot-01/level3_bin/meridian_svc.c; \
		$(UI) ok "Alvo compilado em bin/meridian_svc"; \
	else \
		$(UI) info "Compilador C ausente; pulando compilacao de meridian_svc."; \
	fi

### ================================
### QUALITY & TESTING
### ================================
check:
	$(UI) step "Validando sintaxe shell e bytecode Python..."
	_sh=$$(command -v sh 2> "/dev/null" || echo /bin/sh); \
	find . -type f -name "*.sh" -not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" -exec "$$_sh" -n {} +
	$(PY) -c "import ast, pathlib; [ast.parse(p.read_text(encoding='utf-8'), str(p)) for d in ('polyctf', 'tests', 'tracks') for p in pathlib.Path(d).rglob('*.py')]"
	$(UI) ok "Validacao estatica aprovada"

test:
	$(UI) step "Executando suite de testes PolyCTF..."
	if [ -d "tests" ] && [ "$$($(TASKS) check-py 2> "/dev/null" || true)" = "ok" ]; then \
		$(PY) -m unittest discover -s tests -p "test_*.py" -v; \
	fi
	$(DOCTEST_OPTIONAL)
	$(UI) ok "Todos os testes aprovados"

audit:
	$(TASKS) audit

ci: check test audit lint
	$(UI) ok "Pipeline local aprovada com 100% de sucesso"
# template:sync:local:end local
