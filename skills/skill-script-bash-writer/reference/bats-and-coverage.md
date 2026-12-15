# Bats And Coverage

Unified Bats test setup, isolation, `PATH` mocking, direct helper testing, and 100%
`bashcov` coverage engineering for `scripts/shell/`.

## Unified `tests/setup.bash` Harness

Place every Bats suite in `scripts/shell/tests/<name>.bats` and load the single shared
setup harness instead of duplicating library-load boilerplate:

```bash
#!/usr/bin/env bats

load 'setup'
```

`scripts/shell/tests/setup.bash` automatically:

- Loads `bats-support`, `bats-assert`, and `bats-file` from one consistent helper path.
- Creates a per-test temp directory at `$BATS_TEST_TMPDIR` in `setup()` and removes it
  in `teardown()`.

If a test file needs custom setup (such as prepending a mock `bin/` directory to `PATH`),
do it inside the test or call shared cleanup explicitly so `$BATS_TEST_TMPDIR` is always
created and removed cleanly.

## Running CLIs And Asserting Streams

Resolve script and fixture paths relative to `$BATS_TEST_DIRNAME` (never assume the
caller's working directory):

```bash
SCRIPT_PATH="${BATS_TEST_DIRNAME}/../src/my-script.sh"
FIXTURE_DIR="${BATS_TEST_DIRNAME}/../fixtures/my-script"
```

- **Standard CLI run:** `run bash "${SCRIPT_PATH}" "${input}"` captures exit code in
  `$status` and combined output in `$output` (`assert_success`, `assert_failure`,
  `assert_output`).
- **Separated stdout/stderr (Bats 1.10+):** Use `run --separate-stderr bash ...` when
  verifying stdout JSON purity or checking stderr diagnostics (`$stderr` holds stderr;
  `$output` holds stdout only). `bats-assert` has no `assert_stderr`, so assert directly
  with `[[ "${stderr}" == *"ERROR:"* ]]`.
- **Validate real JSON with `jq`:** Assert
  `printf '%s\n' "${output}" | jq -e '.status == "ok"'` rather than substring greps that
  miss malformed JSON.

## Mocking External Commands Via `PATH`

Isolate external CLI dependencies with executable mock scripts inside
`$BATS_TEST_TMPDIR`:

```bash
@test 'handles external tool output cleanly' {
	local mock_bin="${BATS_TEST_TMPDIR}/bin"
	mkdir -p -- "${mock_bin}"

	cat >"${mock_bin}/git" <<'MOCK'
#!/usr/bin/env bash
if [[ "$1" == "rev-parse" && "$2" == "--abbrev-ref" && "$3" == "HEAD" ]]; then
	printf 'main\n'
	exit 0
fi
printf 'unexpected git args: %s\n' "$*" >&2
exit 1
MOCK
	chmod +x "${mock_bin}/git"

	PATH="${mock_bin}:${PATH}" run --separate-stderr bash "${SCRIPT_PATH}"
	assert_success
}
```

Do not try to mock shell builtins (`cd`, `printf`, `test`) via `PATH` — Bash resolves
builtins before `PATH`. To test missing-dependency `require` failure paths
deterministically, run with a restricted `PATH` pointing to an empty temp bin directory.

## Direct Unit Testing Of Optional Helper Libraries

When a script includes a small `lib/<name>/core.sh` helper, source it directly inside a
`@test` block to cover branches cleanly under `bashcov`:

```bash
@test 'my_script::count_lines counts non-empty lines' {
	# shellcheck source=../lib/my-script/core.sh
	source "${BATS_TEST_DIRNAME}/../lib/my-script/core.sh"
	local sample="${BATS_TEST_TMPDIR}/sample.txt"
	printf 'one\ntwo\n' >"${sample}"

	run my_script::count_lines "${sample}"
	assert_success
	assert_output '2'
}
```

## Reaching 100% `bashcov` Coverage Cleanly

`make -C scripts/shell check` runs `bashcov -- bats tests/*.bats` and **fails below 100%
line coverage**:

- **Always invoke scripts with `bash`, not `sh`:** `bashcov` instruments Bash execution
  via `PS4`; lines run under `/bin/sh` will not register as covered.
- **Keep scripts thin and free of dead branches:** Every `if`/`case` arm in `src/` and
  `lib/` must be reachable and tested. Keep option parsing minimal so unused flags do not
  create uncovered branches.
- **Cover every `getopts` and error path:** Include tests for `-h`, `--help`,
  `-v`/`--verbose`, missing option arguments (`-o` with no value), unknown short/long
  flags, missing required positional arguments, missing dependencies (`EXIT_ENVIRONMENT`),
  and missing/unreadable input files.
- **Never commit `skip` in tests:** Test optional or missing tools deterministically via
  `PATH` mocks so every test runs on every host.
