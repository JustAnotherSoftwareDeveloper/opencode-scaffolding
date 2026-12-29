#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
readonly REPO_ROOT
# shellcheck source=../lib/shared/common.sh
source "${SCRIPT_DIR}/../lib/shared/common.sh"

SCRIPT_NAME="$(basename -- "${BASH_SOURCE[0]}")"
readonly SCRIPT_NAME

ENV_FILE="${REPO_ROOT}/.env"
DRY_RUN=0
NO_RESTART=0

usage() {
	cat <<EOF
Usage: ${SCRIPT_NAME} [-f <path>] [-n] [--no-restart] [-h]

Sync .env entries into the OpenCode background service and restart it.

Options:
  -f, --env-file <path>  Path to .env file (default: <repo-root>/.env)
  -n, --dry-run          Print planned actions without calling opencode
      --no-restart       Sync variables without restarting the service
  -h, --help             Show this help message and exit
EOF
}

usage_err() {
	err "$1"
	usage >&2
	exit "${EXIT_USAGE}"
}

parse_args() {
	local OPTIND=1 opt=""
	while getopts ":hf:n-:" opt; do
		case "${opt}" in
		h) usage && exit "${EXIT_SUCCESS}" ;;
		f) ENV_FILE="${OPTARG}" ;;
		n) DRY_RUN=1 ;;
		:) usage_err "Option -${OPTARG} requires an argument" ;;
		-)
			case "${OPTARG}" in
			help) usage && exit "${EXIT_SUCCESS}" ;;
			dry-run) DRY_RUN=1 ;;
			no-restart) NO_RESTART=1 ;;
			env-file=*) ENV_FILE="${OPTARG#*=}" ;;
			env-file)
				[[ "${OPTIND}" -gt $# ]] && usage_err "Option --env-file requires an argument"
				ENV_FILE="${!OPTIND}"
				OPTIND=$((OPTIND + 1))
				;;
			*) usage_err "Unknown option: --${OPTARG}" ;;
			esac
			;;
		\?) usage_err "Unknown option: -${OPTARG}" ;;
		esac
	done
	shift $((OPTIND - 1))
	[[ $# -gt 0 ]] && usage_err "Unexpected argument: $1"
	return 0
}

strip_quotes() {
	local val="$1"
	if [[ "${#val}" -ge 2 && "${val#\"}" != "${val}" && "${val%\"}" != "${val}" ]]; then
		val="${val#\"}"
		val="${val%\"}"
	elif [[ "${#val}" -ge 2 && "${val#\'}" != "${val}" && "${val%\'}" != "${val}" ]]; then
		val="${val#\'}"
		val="${val%\'}"
	fi
	printf '%s' "${val}"
}

sync_env_stream() {
	local raw_line="" line="" key="" value=""
	local line_no=0 set_count=0 unset_count=0

	while IFS= read -r raw_line || [[ -n "${raw_line}" ]]; do
		line_no=$((line_no + 1))
		line="${raw_line%$'\r'}"
		line="${line#"${line%%[![:space:]]*}"}"
		[[ -z "${line}" || "${line#\#}" != "${line}" ]] && continue
		if [[ "${line#export }" != "${line}" ]]; then
			line="${line#export }"
			line="${line#"${line%%[![:space:]]*}"}"
		fi
		[[ "${line}" == "${line#*=}" ]] && die "Malformed line ${line_no} in ${ENV_FILE}: missing '='" "${EXIT_RUNTIME}"
		key="${line%%=*}"
		key="${key%"${key##*[![:space:]]}"}"
		[[ "${key}" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || die "Invalid variable name on line ${line_no} in ${ENV_FILE}: ${key}" "${EXIT_RUNTIME}"
		value="$(strip_quotes "${line#*=}")"
		if [[ -n "${value}" ]]; then
			if [[ "${DRY_RUN}" -eq 1 ]]; then
				printf '[dry-run] opencode service set env %s <redacted>\n' "${key}"
			else
				opencode service set env "${key}" "${value}"
				printf 'set %s\n' "${key}"
			fi
			set_count=$((set_count + 1))
		else
			if [[ "${DRY_RUN}" -eq 1 ]]; then
				printf '[dry-run] opencode service unset env %s\n' "${key}"
			else
				opencode service unset env "${key}"
				printf 'unset %s\n' "${key}"
			fi
			unset_count=$((unset_count + 1))
		fi
	done

	[[ $((set_count + unset_count)) -eq 0 ]] && die "No variables found in ${ENV_FILE}" "${EXIT_RUNTIME}"
	if [[ "${NO_RESTART}" -eq 0 ]]; then
		if [[ "${DRY_RUN}" -eq 1 ]]; then
			printf '[dry-run] opencode service restart\n'
		else
			opencode service restart
			printf 'restarted opencode service\n'
		fi
	fi
	printf 'Synced %d set, %d unset from %s\n' "${set_count}" "${unset_count}" "${ENV_FILE}"
}

main() {
	parse_args "$@"
	[[ -f "${ENV_FILE}" ]] || die "Env file not found: ${ENV_FILE} (copy .env.example to .env first)" "${EXIT_RUNTIME}"
	[[ "${DRY_RUN}" -eq 0 ]] && require opencode
	sync_env_stream <"${ENV_FILE}"
}

main "$@"
