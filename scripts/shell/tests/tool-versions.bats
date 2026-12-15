#!/usr/bin/env bats

load 'setup'

TOOL_SCRIPT="${BATS_TEST_DIRNAME}/../src/tool-versions.sh"
TOOL_CORE="${BATS_TEST_DIRNAME}/../lib/tool-versions/core.sh"

_make_mock_bin() {
	local bin_dir="${BATS_TEST_TMPDIR}/bin"
	mkdir -p "${bin_dir}"
	local name=""
	for name in "$@"; do
		cat >"${bin_dir}/${name}" <<EOF
#!/usr/bin/env bash
printf '%s 1.0.0\n' '${name}'
EOF
		chmod +x "${bin_dir}/${name}"
	done
	printf '%s' "${bin_dir}"
}

@test 'tool-versions: -h and --help print usage to stdout and exit 0' {
	run --separate-stderr bash "${TOOL_SCRIPT}" --help
	assert_success
	assert_output --partial 'Usage: tool-versions.sh'
	assert_equal "${stderr}" ''

	run --separate-stderr bash "${TOOL_SCRIPT}" -h
	assert_success
	assert_output --partial 'Usage: tool-versions.sh'
	assert_equal "${stderr}" ''
}

@test 'tool-versions: rejects unknown options and positional arguments with exit 2' {
	run --separate-stderr bash "${TOOL_SCRIPT}" --bogus
	assert_failure 2
	assert_equal "${output}" ''
	assert_equal "${stderr%%$'\n'*}" 'ERROR: Unknown option: --bogus'

	run --separate-stderr bash "${TOOL_SCRIPT}" -z
	assert_failure 2
	assert_equal "${output}" ''
	assert_equal "${stderr%%$'\n'*}" 'ERROR: Unknown option: -z'

	run --separate-stderr bash "${TOOL_SCRIPT}" extra-arg
	assert_failure 2
	assert_equal "${output}" ''
	assert_equal "${stderr%%$'\n'*}" 'ERROR: Unexpected argument: extra-arg'
}

@test 'tool-versions: detects all mocked tools and formats valid JSON with -v and --verbose' {
	local mock_bin=""
	mock_bin="$(_make_mock_bin git jq shellcheck shfmt bats node python3)"

	run --separate-stderr env PATH="${mock_bin}:/usr/bin:/bin" bash "${TOOL_SCRIPT}"
	assert_success
	assert_equal "${stderr}" ''
	assert_output --partial '"git": "git 1.0.0"'
	assert_output --partial '"python3": "python3 1.0.0"'
	refute_output --partial '"meta"'

	run --separate-stderr env PATH="${mock_bin}:/usr/bin:/bin" bash "${TOOL_SCRIPT}" --verbose
	assert_success
	assert_output --partial '"meta"'
	assert_output --partial '"bash_version"'

	run --separate-stderr env PATH="${mock_bin}:/usr/bin:/bin" bash "${TOOL_SCRIPT}" -v
	assert_success
	assert_output --partial '"meta"'
}

@test 'tool-versions: skips absent tools and handles unknown probe cleanly' {
	local mock_bin=""
	mock_bin="$(_make_mock_bin git)"
	# Restrict PATH to mock_bin + minimal system utils so remaining tools are absent
	local mini_bin="${BATS_TEST_TMPDIR}/mini"
	mkdir -p "${mini_bin}"
	ln -s "$(command -v bash)" "${mini_bin}/bash"
	ln -s "$(command -v dirname)" "${mini_bin}/dirname"
	ln -s "$(command -v basename)" "${mini_bin}/basename"
	ln -s "$(command -v head)" "${mini_bin}/head"
	ln -s "${mock_bin}/git" "${mini_bin}/git"

	run env PATH="${mini_bin}" "${mini_bin}/bash" "${TOOL_SCRIPT}"
	assert_success
	assert_output --partial '"git": "git 1.0.0"'
	refute_output --partial '"jq":'

	# Direct unit test for unknown tool fallback and JSON sanitizer
	run bash -c '
		source "$1"
		sanitized="$(_tool_versions::sanitize $'\''a\\b"c\nd\re\tf'\'')"
		printf "san=%s\n" "${sanitized}"
		if _tool_versions::probe_one unknown_tool; then
			exit 1
		fi
		printf "unknown_ok\n"
	' _ "${TOOL_CORE}"
	assert_success
	assert_output --partial 'san=a\\b\"c\nd\re\tf'
	assert_output --partial 'unknown_ok'
}
