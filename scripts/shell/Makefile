.PHONY: help run-tool-versions run-sync-service-env lint format format-check test coverage check clean deps-check

SCRIPT_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
SHELL_FILES := $(sort $(wildcard $(SCRIPT_DIR)src/*.sh $(SCRIPT_DIR)lib/shared/*.sh $(SCRIPT_DIR)lib/*/*.sh))

SHELLCHECK := $(shell command -v shellcheck 2>/dev/null)
SHFMT      := $(shell command -v shfmt 2>/dev/null)
BATS       := $(shell command -v bats 2>/dev/null)
BASHCOV    := $(shell command -v bashcov 2>/dev/null)

BATS_ASSERT_SYS  := /usr/lib/bats/bats-assert
BATS_SUPPORT_SYS := /usr/lib/bats/bats-support
BATS_FILE_SYS    := /usr/lib/bats/bats-file

help:
	@printf '%s\n' 'Available targets:'
	@printf '%s\n' '  help                  Show this help message'
	@printf '%s\n' '  run-tool-versions     Detect CLI tool versions and report as JSON'
	@printf '%s\n' '  run-sync-service-env  Sync .env model/variant variables into the OpenCode service'
	@printf '%s\n' '  lint                  Run shellcheck on src/ and lib/'
	@printf '%s\n' '  format                Run shfmt -w on src/ and lib/'
	@printf '%s\n' '  format-check          Run shfmt -d on src/ and lib/'
	@printf '%s\n' '  test                  Run Bats tests under tests/'
	@printf '%s\n' '  coverage              Run Bats under bashcov enforcing 100% line coverage'
	@printf '%s\n' '  check                 Run lint + format-check + test + coverage'
	@printf '%s\n' '  clean                 Remove tmp/ and coverage/ artifacts'
	@printf '%s\n' '  deps-check            Verify shellcheck, shfmt, bats, bashcov, and Bats helpers'

run-tool-versions:
	@bash "$(SCRIPT_DIR)src/tool-versions.sh"

run-sync-service-env:
	@bash "$(SCRIPT_DIR)src/sync-service-env.sh"

lint:
ifndef SHELLCHECK
	$(error shellcheck is not installed; install via apt/brew)
endif
	"$(SHELLCHECK)" -x -S warning -P "$(SCRIPT_DIR)src" $(SHELL_FILES)

format:
ifndef SHFMT
	$(error shfmt is not installed; install via apt/brew)
endif
	"$(SHFMT)" -w $(SHELL_FILES)

format-check:
ifndef SHFMT
	$(error shfmt is not installed; install via apt/brew)
endif
	"$(SHFMT)" -d $(SHELL_FILES)

test:
ifndef BATS
	$(error bats is not installed; install via apt/brew)
endif
	"$(BATS)" "$(SCRIPT_DIR)tests/"*.bats

coverage:
ifndef BASHCOV
	$(error bashcov is not installed; install via 'gem install bashcov')
endif
	@cd "$(SCRIPT_DIR)" && \
	rm -rf coverage && \
	cov_output=$$("$(BASHCOV)" -- bats tests/*.bats 2>&1); \
	status=$$?; \
	printf '%s\n' "$$cov_output"; \
	if [ "$$status" -ne 0 ]; then \
		exit "$$status"; \
	fi; \
	cov_pct=$$(printf '%s\n' "$$cov_output" | sed -n 's/.*Line Coverage: \([0-9.]*\)%.*/\1/p'); \
	if [ -z "$$cov_pct" ]; then \
		printf '%s\n' 'ERROR: Could not parse coverage from bashcov output' >&2; \
		exit 1; \
	fi; \
	if ! awk -v pct="$$cov_pct" 'BEGIN { exit !(pct + 0 >= 100.0) }'; then \
		printf 'FAIL: Line coverage %s%% is below minimum 100%%\n' "$$cov_pct" >&2; \
		exit 1; \
	fi; \
	printf 'PASS: Line coverage %s%% meets minimum 100%%\n' "$$cov_pct"

check: lint format-check test coverage

clean:
	rm -rf "$(SCRIPT_DIR)tmp/" "$(SCRIPT_DIR)coverage/"

deps-check:
	@printf '%s\n' '=== Dependency Check ==='
	@printf 'shellcheck .......... '; \
	if command -v shellcheck >/dev/null 2>&1; then printf 'found (%s)\n' "$$(shellcheck --version 2>&1 | sed -n '2p')"; else printf 'MISSING — apt install shellcheck\n'; fi
	@printf 'shfmt ............... '; \
	if command -v shfmt >/dev/null 2>&1; then printf 'found (%s)\n' "$$(shfmt --version 2>&1)"; else printf 'MISSING — apt install shfmt\n'; fi
	@printf 'bats ................ '; \
	if command -v bats >/dev/null 2>&1; then printf 'found (%s)\n' "$$(bats --version 2>&1)"; else printf 'MISSING — apt install bats\n'; fi
	@printf 'bashcov ............. '; \
	if command -v bashcov >/dev/null 2>&1; then printf 'found (%s)\n' "$$(bashcov --version 2>&1)"; else printf 'MISSING — gem install bashcov\n'; fi
	@printf 'bats-assert ........ '; \
	if [ -d "$(BATS_ASSERT_SYS)" ]; then printf 'found (%s)\n' "$(BATS_ASSERT_SYS)"; else printf 'MISSING — apt install bats-assert\n'; fi
	@printf 'bats-support ....... '; \
	if [ -d "$(BATS_SUPPORT_SYS)" ]; then printf 'found (%s)\n' "$(BATS_SUPPORT_SYS)"; else printf 'MISSING — apt install bats-support\n'; fi
	@printf 'bats-file .......... '; \
	if [ -d "$(BATS_FILE_SYS)" ]; then printf 'found (%s)\n' "$(BATS_FILE_SYS)"; else printf 'MISSING — apt install bats-file\n'; fi
	@printf '%s\n' '========================'
