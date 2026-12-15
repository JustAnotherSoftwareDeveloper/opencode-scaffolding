# shellcheck shell=bash
#
# lib/tool-versions/core.sh — Bash 3.2-safe tool version detection library.
# No set flags; no load-time side effects.

readonly TOOL_VERSIONS_NAMES=(
	git
	jq
	shellcheck
	shfmt
	bats
	node
	python3
)

_tool_versions::sanitize() {
	local str="$1"
	str="${str//\\/\\\\}"
	str="${str//\"/\\\"}"
	str="${str//$'\n'/\\n}"
	str="${str//$'\r'/\\r}"
	str="${str//$'\t'/\\t}"
	printf '%s' "${str}"
}

_tool_versions::probe_one() {
	local tool_name="$1"
	case "${tool_name}" in
	git) git --version 2>/dev/null | head -n 1 ;;
	jq) jq --version 2>/dev/null | head -n 1 ;;
	shellcheck) shellcheck --version 2>/dev/null | head -n 1 ;;
	shfmt) shfmt --version 2>/dev/null | head -n 1 ;;
	bats) bats --version 2>/dev/null | head -n 1 ;;
	node) node --version 2>/dev/null | head -n 1 ;;
	python3) python3 --version 2>&1 | head -n 1 ;;
	*) return 1 ;;
	esac
}

tool_versions::detect() {
	local tool_name=""
	local version_line=""
	local sanitized=""

	for tool_name in "${TOOL_VERSIONS_NAMES[@]}"; do
		if ! command -v "${tool_name}" >/dev/null 2>&1; then
			continue
		fi
		version_line="$(_tool_versions::probe_one "${tool_name}")" || version_line=""
		if [[ -n "${version_line}" ]]; then
			sanitized="$(_tool_versions::sanitize "${version_line}")"
			printf '%s|%s\n' "${tool_name}" "${sanitized}"
		fi
	done
}

tool_versions::report() {
	local verbose="${1:-0}"
	local first=1
	local name=""
	local version_line=""

	printf '{\n  "tools": {\n'
	while IFS='|' read -r name version_line; do
		if [[ "${first}" -eq 1 ]]; then
			first=0
		else
			printf ',\n'
		fi
		printf '    "%s": "%s"' "${name}" "${version_line}"
	done < <(tool_versions::detect)
	printf '\n  }'

	if [[ "${verbose}" -ne 0 ]]; then
		printf ',\n  "meta": {\n'
		printf '    "shell": "%s",\n' "$(_tool_versions::sanitize "${SHELL:-}")"
		printf '    "script_dir": "%s",\n' "$(_tool_versions::sanitize "${SCRIPT_DIR:-}")"
		printf '    "bash_version": "%s"\n' "$(_tool_versions::sanitize "${BASH_VERSION:-}")"
		printf '  }'
	fi
	printf '\n}\n'
}
