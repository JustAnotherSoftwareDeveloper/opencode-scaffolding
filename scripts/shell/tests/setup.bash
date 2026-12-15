#!/usr/bin/env bash

# Shared Bats test setup loading system helpers and per-test BATS_TEST_TMPDIR.
SETUP_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

setup() {
	bats_require_minimum_version 1.5.0
	local bats_support_dir="/usr/lib/bats/bats-support"
	local bats_assert_dir="/usr/lib/bats/bats-assert"
	local bats_file_dir="/usr/lib/bats/bats-file"

	if [[ -d "${bats_support_dir}" ]]; then
		load "${bats_support_dir}/load"
	fi
	if [[ -d "${bats_assert_dir}" ]]; then
		load "${bats_assert_dir}/load"
	fi
	if [[ -d "${bats_file_dir}" ]]; then
		load "${bats_file_dir}/load"
	fi

	BATS_TEST_TMPDIR="$(mktemp -d)"
	export BATS_TEST_TMPDIR
}

teardown() {
	if [[ -n "${BATS_TEST_TMPDIR:-}" && -d "${BATS_TEST_TMPDIR}" ]]; then
		rm -rf -- "${BATS_TEST_TMPDIR}"
	fi
}
