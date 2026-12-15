#!/usr/bin/env bats

load 'setup'

COMMON_SH="${BATS_TEST_DIRNAME}/../lib/shared/common.sh"

@test 'common.sh: exports exit code constants and logs err/info' {
	run bash -c '
		source "$1"
		printf "codes=%s,%s,%s,%s\n" "$EXIT_SUCCESS" "$EXIT_RUNTIME" "$EXIT_USAGE" "$EXIT_ENVIRONMENT"
		err "bad thing"
		info "hidden info"
		__verbose=1 info "visible info"
	' _ "${COMMON_SH}"
	assert_success
	assert_output --partial 'codes=0,1,2,3'
	assert_output --partial 'ERROR: bad thing'
	assert_output --partial 'INFO: visible info'
	refute_output --partial 'hidden info'
}

@test 'common.sh: die exits with default EXIT_RUNTIME or explicit code' {
	run bash -c 'source "$1"; die "runtime boom"' _ "${COMMON_SH}"
	assert_failure 1
	assert_output 'ERROR: runtime boom'

	run bash -c 'source "$1"; die "bad usage" "$EXIT_USAGE"' _ "${COMMON_SH}"
	assert_failure 2
	assert_output 'ERROR: bad usage'
}

@test 'common.sh: require succeeds for present commands and exits 3 on missing' {
	run bash -c 'source "$1"; require bash printf' _ "${COMMON_SH}"
	assert_success

	run bash -c 'source "$1"; require definitely-not-a-real-cmd-xyz' _ "${COMMON_SH}"
	assert_failure 3
	assert_output --partial 'ERROR: required command not found: definitely-not-a-real-cmd-xyz'
}

@test 'common.sh: register_cleanup runs registered tasks in LIFO order on EXIT' {
	local log_file="${BATS_TEST_TMPDIR}/cleanup.log"
	run bash -c '
		source "$1"
		LOG_FILE="$2"
		_step_one() { printf "first\n" >> "${LOG_FILE}"; }
		_step_two() { printf "second\n" >> "${LOG_FILE}"; }
		register_cleanup _step_one _step_two
	' _ "${COMMON_SH}" "${log_file}"
	assert_success
	run cat "${log_file}"
	assert_output $'second\nfirst'
}
