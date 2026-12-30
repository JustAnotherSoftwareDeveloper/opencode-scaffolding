# Thin repository facade. Rule logic lives in the owning centralized CLIs:
#   - `check-skill` (scripts/python) validates one skill and emits the selected-path stream.
#   - `lint-md` (scripts/node) owns Markdown lint profiles.
#   - `validate-skill-meta` (scripts/python) sweeps all SKILL.md frontmatter.
#   - `check-python`, `check-node`, `check-shell`, `check-scripts` run runtime quality gates.

.DEFAULT_GOAL := help
.PHONY: help sync-service-env check-skill lint-md validate-skill-meta check-python check-node check-shell check-scripts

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
	@printf '%s\n' '  check-python         Run ruff, pyright, 100% unit coverage, and pytest in scripts/python'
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
	@uv run --directory "$(PYTHON_PROJECT)" ruff format --check src tests
	@uv run --directory "$(PYTHON_PROJECT)" ruff check src tests
	@uv run --directory "$(PYTHON_PROJECT)" pyright
	@COVERAGE_FILE=.coverage.unit uv run --directory "$(PYTHON_PROJECT)" pytest \
		-c pyproject.toml -o addopts= --import-mode=importlib tests -m unit \
		--cov=cli --cov=lib --cov-config=pyproject.toml \
		--cov-report=term-missing --cov-fail-under=100 -q
	@uv run --directory "$(PYTHON_PROJECT)" pytest -q

check-node:
	@bun run --cwd "$(NODE_PROJECT)" typecheck
	@bun run --cwd "$(NODE_PROJECT)" lint
	@bun run --cwd "$(NODE_PROJECT)" test:unit:coverage
	@bun run --cwd "$(NODE_PROJECT)" test

check-shell:
	@$(MAKE) -C "$(SHELL_PROJECT)" check

check-scripts: check-python check-node check-shell
