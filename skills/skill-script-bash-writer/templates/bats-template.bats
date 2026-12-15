#!/usr/bin/env bats

load 'setup'

SCRIPT_PATH="${BATS_TEST_DIRNAME}/../src/<script-name>.sh"

@test '<script-name>: --help prints usage to stdout and exits 0' {
	run --separate-stderr bash "${SCRIPT_PATH}" --help
	assert_success
	[[ "${output}" == *"Usage:"* ]]
	[[ "${stderr}" == "" ]]
}

@test '<script-name>: missing required argument prints ERROR and exits 2' {
	run --separate-stderr bash "${SCRIPT_PATH}"
	assert_failure 2
	[[ "${output}" == "" ]]
	[[ "${stderr}" == *"ERROR:"* ]]
}

@test '<script-name>: unknown option prints ERROR and exits 2' {
	run --separate-stderr bash "${SCRIPT_PATH}" --bogus
	assert_failure 2
	[[ "${stderr}" == *"ERROR: Unknown option: --bogus"* ]]
}

@test '<script-name>: missing file prints ERROR and exits 1' {
	run --separate-stderr bash "${SCRIPT_PATH}" "${BATS_TEST_TMPDIR}/missing.txt"
	assert_failure 1
	[[ "${stderr}" == *"ERROR: File not found:"* ]]
}

@test '<script-name>: emits valid JSON on stdout and INFO on stderr when verbose' {
	local input_file="${BATS_TEST_TMPDIR}/input.txt"
	printf 'alpha\nbeta\n' >"${input_file}"

	run --separate-stderr bash "${SCRIPT_PATH}" --verbose "${input_file}"
	assert_success
	printf '%s\n' "${output}" | jq -e '.status == "ok" and .lines == 2'
	[[ "${stderr}" == *"INFO: Processing"* ]]
}
