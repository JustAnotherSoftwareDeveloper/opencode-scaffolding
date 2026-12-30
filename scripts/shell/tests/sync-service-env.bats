#!/usr/bin/env bats

load 'setup'

SYNC_SCRIPT="${BATS_TEST_DIRNAME}/../src/sync-service-env.sh"

_make_mock_opencode() {
	local bin_dir="${BATS_TEST_TMPDIR}/bin"
	local log_file="${BATS_TEST_TMPDIR}/opencode.log"
	mkdir -p "${bin_dir}"
	: >"${log_file}"
	cat >"${bin_dir}/opencode" <<EOF
#!/usr/bin/env bash
printf '%s\n' "\$*" >>"${log_file}"
EOF
	chmod +x "${bin_dir}/opencode"
	printf '%s' "${bin_dir}"
}

@test 'sync-service-env: -h and --help print usage to stdout and exit 0' {
	run --separate-stderr bash "${SYNC_SCRIPT}" --help
	assert_success
	assert_output --partial 'Usage: sync-service-env.sh'
	assert_equal "${stderr}" ''

	run --separate-stderr bash "${SYNC_SCRIPT}" -h
	assert_success
	assert_output --partial 'Usage: sync-service-env.sh'
	assert_equal "${stderr}" ''
}

@test 'sync-service-env: rejects unknown options, missing args, and positional args with exit 2' {
	run --separate-stderr bash "${SYNC_SCRIPT}" --bogus
	assert_failure 2
	assert_equal "${output}" ''
	assert_equal "${stderr%%$'\n'*}" 'ERROR: Unknown option: --bogus'

	run --separate-stderr bash "${SYNC_SCRIPT}" -z
	assert_failure 2
	assert_equal "${output}" ''
	assert_equal "${stderr%%$'\n'*}" 'ERROR: Unknown option: -z'

	run --separate-stderr bash "${SYNC_SCRIPT}" -f
	assert_failure 2
	assert_equal "${output}" ''
	assert_equal "${stderr%%$'\n'*}" 'ERROR: Option -f requires an argument'

	run --separate-stderr bash "${SYNC_SCRIPT}" --env-file
	assert_failure 2
	assert_equal "${output}" ''
	assert_equal "${stderr%%$'\n'*}" 'ERROR: Option --env-file requires an argument'

	run --separate-stderr bash "${SYNC_SCRIPT}" extra-arg
	assert_failure 2
	assert_equal "${output}" ''
	assert_equal "${stderr%%$'\n'*}" 'ERROR: Unexpected argument: extra-arg'
}

@test 'sync-service-env: fails cleanly on missing env file, missing opencode, empty file, or bad syntax' {
	run --separate-stderr bash "${SYNC_SCRIPT}" --env-file "${BATS_TEST_TMPDIR}/missing.env"
	assert_failure 1
	assert_equal "${stderr%%$'\n'*}" "ERROR: Env file not found: ${BATS_TEST_TMPDIR}/missing.env (copy .env.example to .env first)"

	local valid_env="${BATS_TEST_TMPDIR}/valid.env"
	printf 'OPENCODE_MODEL="openrouter/test"\n' >"${valid_env}"

	local mini_bin="${BATS_TEST_TMPDIR}/mini"
	mkdir -p "${mini_bin}"
	ln -s "$(command -v bash)" "${mini_bin}/bash"
	ln -s "$(command -v dirname)" "${mini_bin}/dirname"
	ln -s "$(command -v basename)" "${mini_bin}/basename"

	run --separate-stderr env PATH="${mini_bin}" "${mini_bin}/bash" "${SYNC_SCRIPT}" -f "${valid_env}"
	assert_failure 3
	assert_equal "${stderr}" 'ERROR: required command not found: opencode'

	local empty_env="${BATS_TEST_TMPDIR}/empty.env"
	printf '# only comments\n\n' >"${empty_env}"
	run --separate-stderr bash "${SYNC_SCRIPT}" --dry-run --env-file="${empty_env}"
	assert_failure 1
	assert_equal "${stderr}" "ERROR: No variables found in ${empty_env}"

	local no_eq_env="${BATS_TEST_TMPDIR}/no-eq.env"
	printf 'OPENCODE_MODEL\n' >"${no_eq_env}"
	run --separate-stderr bash "${SYNC_SCRIPT}" -n -f "${no_eq_env}"
	assert_failure 1
	assert_equal "${stderr}" "ERROR: Malformed line 1 in ${no_eq_env}: missing '='"

	local bad_key_env="${BATS_TEST_TMPDIR}/bad-key.env"
	printf '123_BAD="value"\n' >"${bad_key_env}"
	run --separate-stderr bash "${SYNC_SCRIPT}" -n -f "${bad_key_env}"
	assert_failure 1
	assert_equal "${stderr}" "ERROR: Invalid variable name on line 1 in ${bad_key_env}: 123_BAD"
}

@test 'sync-service-env: syncs set/unset entries, handles quotes and export, and restarts service' {
	local mock_bin=""
	mock_bin="$(_make_mock_opencode)"
	local log_file="${BATS_TEST_TMPDIR}/opencode.log"
	local env_file="${BATS_TEST_TMPDIR}/test.env"

	printf '# comment line\r\n\n  export OPENCODE_MODEL="openrouter/moonshotai/kimi-k3.1-pro"\r\nOPENCODE_WORKER_MODEL='\''openrouter/deepseek/deepseek-v4.1-flash-1214#low'\''\nOPENCODE_ORCHESTRATOR_MODEL=openrouter/moonshotai/kimi-k3.1-pro#high\nOPENCODE_PLANNER_MODEL=""\nOPENCODE_EXTRA_EMPTY=' >"${env_file}"

	run --separate-stderr env PATH="${mock_bin}:/usr/bin:/bin" bash "${SYNC_SCRIPT}" --env-file "${env_file}"
	assert_success
	assert_equal "${stderr}" ''
	assert_output --partial 'set OPENCODE_MODEL'
	assert_output --partial 'set OPENCODE_WORKER_MODEL'
	assert_output --partial 'set OPENCODE_ORCHESTRATOR_MODEL'
	assert_output --partial 'unset OPENCODE_PLANNER_MODEL'
	assert_output --partial 'unset OPENCODE_EXTRA_EMPTY'
	assert_output --partial 'restarted opencode service'
	assert_output --partial "Synced 3 set, 2 unset from ${env_file}"
	refute_output --partial 'kimi-k3.1-pro'

	run cat "${log_file}"
	assert_line --index 0 'service set env OPENCODE_MODEL openrouter/moonshotai/kimi-k3.1-pro'
	assert_line --index 1 'service set env OPENCODE_WORKER_MODEL openrouter/deepseek/deepseek-v4.1-flash-1214#low'
	assert_line --index 2 'service set env OPENCODE_ORCHESTRATOR_MODEL openrouter/moonshotai/kimi-k3.1-pro#high'
	assert_line --index 3 'service unset env OPENCODE_PLANNER_MODEL'
	assert_line --index 4 'service unset env OPENCODE_EXTRA_EMPTY'
	assert_line --index 5 'service restart'
}

@test 'sync-service-env: supports --dry-run and --no-restart' {
	local mock_bin=""
	mock_bin="$(_make_mock_opencode)"
	local log_file="${BATS_TEST_TMPDIR}/opencode.log"
	local env_file="${BATS_TEST_TMPDIR}/test.env"

	printf 'OPENCODE_MODEL="openrouter/test#high"\nOPENCODE_PLANNER_MODEL=""\n' >"${env_file}"

	run --separate-stderr bash "${SYNC_SCRIPT}" --dry-run --env-file="${env_file}"
	assert_success
	assert_equal "${stderr}" ''
	assert_output --partial '[dry-run] opencode service set env OPENCODE_MODEL <redacted>'
	assert_output --partial '[dry-run] opencode service unset env OPENCODE_PLANNER_MODEL'
	assert_output --partial '[dry-run] opencode service restart'
	refute_output --partial 'openrouter/test'

	run --separate-stderr env PATH="${mock_bin}:/usr/bin:/bin" bash "${SYNC_SCRIPT}" --no-restart -f "${env_file}"
	assert_success
	assert_equal "${stderr}" ''
	refute_output --partial 'restarted opencode service'

	run cat "${log_file}"
	assert_line --index 0 'service set env OPENCODE_MODEL openrouter/test#high'
	assert_line --index 1 'service unset env OPENCODE_PLANNER_MODEL'
	refute_output --partial 'service restart'
}
