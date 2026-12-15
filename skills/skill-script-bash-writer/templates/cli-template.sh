#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR

# shellcheck source=../lib/shared/common.sh
source "${SCRIPT_DIR}/../lib/shared/common.sh"

SCRIPT_NAME="$(basename -- "${BASH_SOURCE[0]}")"
readonly SCRIPT_NAME

INPUT_FILE=""
OUTPUT_FILE=""

usage() {
	cat <<EOF
Usage: ${SCRIPT_NAME} [options] <input-file>

Options:
  -h, --help         Show this help message and exit 0
  -o, --output FILE  Write JSON result to FILE (default: stdout)
  -v, --verbose      Print diagnostic messages to stderr

Arguments:
  <input-file>       Path to an existing input file

Exit codes:
  0  Success (including --help)
  1  Runtime error
  2  Usage error
  3  Environment error (missing dependency)
EOF
}

parse_args() {
	local OPTIND=1
	local opt
	while getopts ":ho:v-:" opt; do
		case "${opt}" in
		h)
			usage
			exit "${EXIT_SUCCESS}"
			;;
		o)
			OUTPUT_FILE="${OPTARG}"
			;;
		v)
			__verbose=1
			;;
		-)
			case "${OPTARG}" in
			help)
				usage
				exit "${EXIT_SUCCESS}"
				;;
			output=*)
				OUTPUT_FILE="${OPTARG#*=}"
				;;
			verbose)
				__verbose=1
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
		:)
			err "Option -${OPTARG} requires an argument"
			usage >&2
			exit "${EXIT_USAGE}"
			;;
		esac
	done
	shift $((OPTIND - 1))

	if [[ $# -ne 1 ]]; then
		err "Expected exactly one <input-file> argument"
		usage >&2
		exit "${EXIT_USAGE}"
	fi
	INPUT_FILE="$1"
}

main() {
	parse_args "$@"
	require jq

	if [[ ! -f "${INPUT_FILE}" ]]; then
		die "File not found: ${INPUT_FILE}" "${EXIT_RUNTIME}"
	fi

	info "Processing ${INPUT_FILE}"

	local line_count
	line_count="$(wc -l <"${INPUT_FILE}" | tr -d '[:space:]')"

	local payload
	payload="$(jq -n \
		--arg status "ok" \
		--arg input "${INPUT_FILE}" \
		--argjson lines "${line_count}" \
		'{status: $status, input: $input, lines: $lines}')"

	if [[ -n "${OUTPUT_FILE}" ]]; then
		printf '%s\n' "${payload}" >"${OUTPUT_FILE}"
	else
		printf '%s\n' "${payload}"
	fi
}

main "$@"
