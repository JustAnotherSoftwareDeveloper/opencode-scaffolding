# shellcheck shell=bash
#
# Core logic module for <script-name>.
# Source from src/<script-name>.sh. Do not call `set` or execute logic at load time.
# Maintain macOS Bash 3.2 compatibility (no declare -A, mapfile, or [[ -v ]]).

# <namespace>::<function_name> ARG
#   Describe behavior, stdout output, and non-zero return codes.
<namespace>::<function_name>() {
	local input="${1:?input argument is required}"
	local normalized
	normalized="$(_<helper_name> "${input}")"
	printf '%s\n' "${normalized}"
}

# _<helper_name> VALUE
#   Internal helper prefixed with underscore.
_<helper_name>() {
	local value="${1:?value is required}"
	printf '%s\n' "${value}"
}
