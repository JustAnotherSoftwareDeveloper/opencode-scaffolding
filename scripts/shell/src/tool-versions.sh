#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
# shellcheck source=../lib/shared/common.sh
source "${SCRIPT_DIR}/../lib/shared/common.sh"
# shellcheck source=../lib/tool-versions/core.sh
source "${SCRIPT_DIR}/../lib/tool-versions/core.sh"

SCRIPT_NAME="$(basename -- "${BASH_SOURCE[0]}")"
readonly SCRIPT_NAME

VERBOSE=0

usage() {
	cat <<EOF
Usage: ${SCRIPT_NAME} [options]

Detect common development CLI tools and report their versions as JSON.

Options:
  -h, --help     Show this help message and exit
  -v, --verbose  Include shell environment metadata in JSON output

Exit codes:
  0  Success
  1  Runtime error
  2  Usage error
  3  Environment error
EOF
}

parse_args() {
	local OPTIND=1
	local opt=""
	while getopts ":hv-:" opt; do
		case "${opt}" in
		h)
			usage
			exit "${EXIT_SUCCESS}"
			;;
		v)
			VERBOSE=1
			;;
		-)
			case "${OPTARG}" in
			help)
				usage
				exit "${EXIT_SUCCESS}"
				;;
			verbose)
				VERBOSE=1
				;;
			*)
				err "Unknown option: --${OPTARG}"
				usage >&2
				exit "${EXIT_USAGE}"
				;;
			esac
			;;
		\?)
			err "Unknown option: -${OPTARG}"
			usage >&2
			exit "${EXIT_USAGE}"
			;;
		esac
	done
	shift $((OPTIND - 1))

	if [[ $# -gt 0 ]]; then
		err "Unexpected argument: $1"
		usage >&2
		exit "${EXIT_USAGE}"
	fi
}

main() {
	parse_args "$@"
	local json
	json="$(tool_versions::report "${VERBOSE}")"
	printf '%s\n' "${json}"
}

main "$@"
