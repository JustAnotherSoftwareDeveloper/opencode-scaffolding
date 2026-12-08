# Thin repository facade. Rule logic lives in the owning CLIs:
#   - `python -m cli.check_skill` validates one skill and emits the selected-path stream.
#   - `scripts/node/src/cli/lint-md.ts` owns Markdown lint profiles.
# This file forwards arguments, preserves the raw input boundary, rejects a
# non-file `MD`, blocks Bun when the producer fails or emits nothing, and cleans
# up its temporary stream.

.DEFAULT_GOAL := help
.PHONY: help check-skill lint-md

ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
PYTHON_PROJECT := $(ROOT)/scripts/python
LINT_MD := $(ROOT)/scripts/node/src/cli/lint-md.ts

SKILL ?=
REQUIRE ?=
MD ?=

# Replace Make/shell metacharacters that cannot survive the forwarding layer.
# This runs while the file is read, so a rejected value fails before any child.
define reject_raw_literals
$(if $(findstring $$,$(value $(1))),$(error $(1) contains an unsupported literal: dollar sign))
$(if $(findstring `,$(value $(1))),$(error $(1) contains an unsupported literal: backtick))
$(if $(findstring ",$(value $(1))),$(error $(1) contains an unsupported literal: double quote))
$(if $(findstring \,$(value $(1))),$(error $(1) contains an unsupported literal: backslash))
endef

# Raw-variable validation uses `value` for unexpanded text; spaces are preserved
# because values are never split here. Only the invoked target validates.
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
	@printf '%s\n' '  help         Show this help message (default)'
	@printf '%s\n' '  check-skill  Validate one skill workspace and lint its selected Markdown'
	@printf '%s\n' '               make -C <root> check-skill SKILL=<skill-path> [REQUIRE=<a:b>]'
	@printf '%s\n' '  lint-md      Lint one Markdown file with the generic profile'
	@printf '%s\n' '               make -C <root> lint-md MD=<one-markdown-file>'
	@printf '%s\n' ''
	@printf '%s\n' 'SKILL accepts a repository-relative or absolute path contained in the root.'
	@printf '%s\n' 'REQUIRE is an optional skill-relative colon-separated disclosure list.'
	@printf '%s\n' 'Quote assignments that contain spaces. A raw dollar sign is rejected.'
	@printf '%s\n' 'There is no global gate; language checks stay with their own targets.'

check-skill:
	@set -eu; \
	tmp=$$(mktemp "$${TMPDIR:-/tmp}/opencode-check-skill.XXXXXX"); \
	trap 'rm -f "$$tmp"' EXIT HUP INT TERM; \
	uv run --project "$(PYTHON_PROJECT)" python -m cli.check_skill \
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
