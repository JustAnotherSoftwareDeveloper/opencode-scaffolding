# Thin repository facade. Rule logic lives in the owning centralized CLIs:
#   - `check-skill` (scripts/python) validates one skill and emits the selected-path stream.
#   - `lint-md` (scripts/node) owns Markdown lint profiles.
#   - `validate-skill-meta` (scripts/python) sweeps all SKILL.md frontmatter.
#   - `check-python`, `check-python-wheel`, `check-node`, `check-shell`, `check-scripts` run quality gates.

.DEFAULT_GOAL := help
.PHONY: help sync-service-env check-skill lint-md validate-skill-meta check-python check-python-wheel check-node check-shell check-scripts

ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
PYTHON_PROJECT := $(ROOT)/scripts/python
NODE_PROJECT := $(ROOT)/scripts/node
SHELL_PROJECT := $(ROOT)/scripts/shell
LINT_MD := $(NODE_PROJECT)/src/cli/lint-md.ts

SKILL ?=
REQUIRE ?=
MD ?=

# Reject Make/shell metacharacters that cannot survive the forwarding layer.
define reject_raw_literals
$(if $(findstring $$,$(value $(1))),$(error $(1) contains an unsupported literal: dollar sign))
$(if $(findstring `,$(value $(1))),$(error $(1) contains an unsupported literal: backtick))
$(if $(findstring ",$(value $(1))),$(error $(1) contains an unsupported literal: double quote))
$(if $(findstring \,$(value $(1))),$(error $(1) contains an unsupported literal: backslash))
endef

ifeq ($(filter check-skill,$(MAKECMDGOALS)),check-skill)
$(if $(strip $(value SKILL)),,$(error SKILL is required: make check-skill SKILL=<path> [REQUIRE=<a:b>]))
$(call reject_raw_literals,SKILL)
$(call reject_raw_literals,REQUIRE)
endif

ifeq ($(filter lint-md,$(MAKECMDGOALS)),lint-md)
$(if $(strip $(value MD)),,$(error MD is required: make lint-md MD=<one Markdown file>))
$(call reject_raw_literals,MD)
endif

help:
	@printf '%s\n' 'Available targets:'
	@printf '%s\n' '  help                 Show this help message (default)'
	@printf '%s\n' '  sync-service-env     Sync .env into the OpenCode background service and restart it'
	@printf '%s\n' '  check-skill          Validate one skill workspace and lint its selected Markdown'
	@printf '%s\n' '                       make -C <root> check-skill SKILL=<skill-path> [REQUIRE=<a:b>]'
	@printf '%s\n' '  lint-md              Lint one Markdown file with the generic profile'
	@printf '%s\n' '                       make -C <root> lint-md MD=<one-markdown-file>'
	@printf '%s\n' '  validate-skill-meta  Validate SKILL.md frontmatter across all skills'
	@printf '%s\n' '  check-python         Run lock check, ruff, pyright, verifytypes, 100% unit coverage, and pytest'
	@printf '%s\n' '  check-python-wheel   Build wheel, install in isolated temp venv, and smoke-test outside checkout'
	@printf '%s\n' '  check-node           Run typecheck, biome, 100% unit coverage, and tests in scripts/node'
	@printf '%s\n' '  check-shell          Run shellcheck, shfmt, bats, and 100% bashcov in scripts/shell'
	@printf '%s\n' '  check-scripts        Run check-python, check-node, and check-shell'

sync-service-env:
	@bash "$(SHELL_PROJECT)/src/sync-service-env.sh"

check-skill:
	@set -eu; \
	tmp=$$(mktemp "$${TMPDIR:-/tmp}/opencode-check-skill.XXXXXX"); \
	trap 'rm -f "$$tmp"' EXIT HUP INT TERM; \
	uv run --project "$(PYTHON_PROJECT)" check-skill \
		--root "$(ROOT)" \
		--skill "$(SKILL)" \
		$(if $(strip $(value REQUIRE)),--require-list "$(REQUIRE)") \
		--selected-paths "$$tmp"; \
	if [ ! -s "$$tmp" ]; then \
		printf '%s\n' 'Error: selected path stream is empty; Bun will not run' >&2; \
		exit 1; \
	fi; \
	bun "$(LINT_MD)" --paths-from "$$tmp"

lint-md:
	@set -eu; \
	if [ ! -f "$(MD)" ]; then \
		printf 'Error: MD must name one Markdown file (directories are not linted): %s\n' "$(MD)" >&2; \
		exit 1; \
	fi; \
	bun "$(LINT_MD)" -- "$(MD)"

validate-skill-meta:
	@uv run --directory "$(PYTHON_PROJECT)" validate-skill-meta "$(ROOT)"/skills/*/SKILL.md --format text

check-python:
	@uv lock --directory "$(PYTHON_PROJECT)" --check
	@uv run --directory "$(PYTHON_PROJECT)" ruff format --check src tests
	@uv run --directory "$(PYTHON_PROJECT)" ruff check src tests
	@uv run --directory "$(PYTHON_PROJECT)" pyright
	@uv run --directory "$(PYTHON_PROJECT)" pyright --verifytypes lib --ignoreexternal
	@COVERAGE_FILE=.coverage.unit uv run --directory "$(PYTHON_PROJECT)" pytest \
		-c pyproject.toml -o addopts= --import-mode=importlib tests -m unit \
		--cov=cli --cov=lib --cov-config=pyproject.toml \
		--cov-report=term-missing --cov-fail-under=100 -q
	@uv run --directory "$(PYTHON_PROJECT)" pytest -q

check-python-wheel:
	@set -eu; \
	tmp=$$(mktemp -d "$${TMPDIR:-/tmp}/opencode-check-wheel.XXXXXX"); \
	trap 'rm -rf "$$tmp"' EXIT HUP INT TERM; \
	py=$$(uv python find --directory "$(PYTHON_PROJECT)"); \
	uv export --directory "$(PYTHON_PROJECT)" --frozen --no-dev --no-emit-project --no-hashes --output-file "$$tmp/requirements.txt" >/dev/null; \
	uv build --directory "$(PYTHON_PROJECT)" --wheel --out-dir "$$tmp/dist"; \
	uv venv --python "$$py" "$$tmp/venv"; \
	uv pip install --offline --python "$$tmp/venv/bin/python" --no-deps "$$tmp/dist"/*.whl && \
	uv pip install --offline --python "$$tmp/venv/bin/python" --no-deps -r "$$tmp/requirements.txt"; \
	( \
		cd "$$tmp" && \
		env -u OPENCODE_REPO_ROOT "$$tmp/venv/bin/python" -c 'import cli, lib, lib.skill_metadata, lib.task_packets; assert "site-packages" in str(lib.__file__) and "site-packages" in str(cli.__file__); tp = lib.task_packets.load_task_packet_schema(); sm = lib.skill_metadata.load_skill_metadata_schema(); assert isinstance(tp, dict) and tp.get("type") == "object"; assert isinstance(sm, dict) and sm.get("type") == "object"' && \
		for cmd in check-skill collect-skills init-task-packet plan-audit render-task-markdown validate-skill-meta validate-task-structure; do \
			env -u OPENCODE_REPO_ROOT "$$tmp/venv/bin/$$cmd" --help >/dev/null; \
		done \
	)

check-node:
	@bun run --cwd "$(NODE_PROJECT)" typecheck
	@bun run --cwd "$(NODE_PROJECT)" lint
	@bun run --cwd "$(NODE_PROJECT)" test:unit:coverage
	@bun run --cwd "$(NODE_PROJECT)" test

check-shell:
	@$(MAKE) -C "$(SHELL_PROJECT)" check

check-scripts: check-python check-node check-shell
