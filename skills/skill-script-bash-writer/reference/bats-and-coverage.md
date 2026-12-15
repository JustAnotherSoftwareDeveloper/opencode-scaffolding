# Bats And Coverage

Bats test setup, isolation, mocking, direct library testing, and 100% `bashcov` coverage
engineering for `scripts/shell/`.

## Use The Repo's Shared `tests/setup.bash`

Place every new test suite in `scripts/shell/tests/<name>.bats` and load the existing
shared harness instead of duplicating library-load boilerplate:

```bash
#!/usr/bin/env bats

load 'setup'
```

`scripts/shell/tests/setup.bash` automatically:

- Loads `/usr/lib/bats/bats-support/load`, `/usr/lib/bats/bats-assert/load`, and
  `/usr/lib/bats/bats-file/load` when present.
- Creates a per-test temp directory at `$BATS_TEST_TMPDIR` in `setup()` and removes it
  in `teardown()`.

If a test file needs custom `setup()` or `teardown()` logic (such as adding a mock
directory to `PATH`), create a local helper inside the test or call the cleanup explicitly
so `$BATS_TEST_TMPDIR` is still created and removed cleanly.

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
  `$output` holds stdout only). `bats-assert` does not provide `assert_stderr`, so assert
  directly with `[[ "${stderr}" == *"ERROR:"* ]]`.
- **Validate real JSON with `jq`:** Assert `printf '%s\n' "${output}" | jq -e '.status == "ok"'`
  rather than fragile substring greps that miss malformed JSON.

## Mocking External Commands Via `PATH`

Isolate external CLI dependencies with executable mock scripts in `$BATS_TEST_TMPDIR`:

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
builtins before `PATH`.

## Direct Unit Testing Of `lib/` Functions

To exercise hard-to-trigger helper branches cleanly under `bashcov`, source
`lib/<name>/core.sh` directly inside a `@test` block:

```bash
@test 'core::count_lines counts non-empty lines' {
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

`make -C scripts/shell check` runs `bashcov -- bats test/*.bats tests/*.bats` and fails
below **100% line coverage**:

- **Always invoke scripts with `bash`, not `sh`:** `bashcov` instruments Bash execution
  via `PS4`; lines run under `/bin/sh` will not register as covered.
- **Avoid dead defensive branches:** Every `if`/`case` arm in `src/` and `lib/` must be
  reachable and tested. Keep option parsing minimal so you don't add unused flags whose
  branches go uncovered.
- **Cover every `getopts` error path:** Include tests for `-h`, `--help`, `-v`/`--verbose`,
  missing option argument (`-o` with no value), unknown short flag (`-z`), unknown long
  flag (`--bogus`), missing required positional argument, and missing/unreadable input
  files.
- **Never commit `skip` in tests** unless guarding an optional host tool already
  conditioned in legacy tests; for new scripts, mock missing tools via a restricted
  `PATH` (e.g., `PATH="/usr/bin:/bin"` or a clean mock bin dir) to test `require` failure
  paths deterministically.
