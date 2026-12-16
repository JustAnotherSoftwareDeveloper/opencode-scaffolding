# Async And Parallel Testing

Scale async and parallel pytest suites without event-loop mismatches, cross-worker
database collisions, or flaky order-dependent failures.

## `pytest-asyncio` 1.x Loop Scoping (No Legacy `event_loop` Fixture!)

**Critical `pytest-asyncio` 1.0+ breaking change:** Overriding a custom `event_loop`
fixture in `conftest.py` has been **completely removed and is silently ignored**. Keeping
a legacy `def event_loop(): ...` fixture in `conftest.py` triggers
`RuntimeError: Task got Future <Pending> attached to a different loop` whenever a
session-scoped async engine or HTTP client is used by function-scoped async tests.

Configure loop scopes explicitly in `pyproject.toml` (matching `"session"` when sharing
session-scoped async engines/clients across tests):

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_test_loop_scope = "session"
asyncio_default_fixture_loop_scope = "session"
```

- When only specific integration tests share a session loop while unit tests keep isolated
  function loops, set the global defaults to `"function"` and scope the shared fixtures and
  tests explicitly:
  - `@pytest_asyncio.fixture(scope="session", loop_scope="session")`
  - `@pytest.mark.asyncio(loop_scope="session")`
- **Testing library code across `asyncio` and `trio`:** Use `anyio`'s pytest plugin
  (`@pytest.mark.anyio`) when your library targets backend-agnostic structured concurrency.
- **Testing cancellation, timeouts, and unawaited coroutines:** Keep `filterwarnings =
  ["error"]` active so forgotten `await` calls (`RuntimeWarning: coroutine '...' was never
  awaited`) fail the test suite immediately. Exercise `asyncio.TaskGroup` failure
  propagation and `CancelledError` cleanup explicitly using `asyncio.Event` coordination
  instead of brittle `asyncio.sleep(0.05)` timing assumptions.

## Parallel Execution With `pytest-xdist` (`-n auto`)

Running `uv run pytest -n auto` spawns multiple worker processes (`gw0`, `gw1`, ...).
Shared mutable external state breaks immediately under parallel workers unless you isolate
by `worker_id`:

- **Per-worker database or schema isolation:** Inject pytest-xdist's built-in `worker_id`
  fixture (`"master"` when running without `-n`, `"gw0"`, `"gw1"`, ... under xdist) to spin
  up either one Postgres Testcontainer per worker or one unique schema/database
  (`test_db_{worker_id}`) inside a shared Postgres service.
- **One-time shared file/container setup across xdist workers (`FileLock`):** When a
  session fixture builds an expensive immutable artifact once (such as compiling assets or
  downloading a large model), coordinate across workers via `tmp_path_factory.getbasetemp().parent`
  and `filelock.FileLock`:

```python
import json
from pathlib import Path
from filelock import FileLock
import pytest


@pytest.fixture(scope="session")
def shared_dataset(tmp_path_factory: pytest.TempPathFactory, worker_id: str) -> Path:
    if worker_id == "master":
        return build_dataset(tmp_path_factory.mktemp("data"))

    root_tmp = tmp_path_factory.getbasetemp().parent
    marker = root_tmp / "dataset.json"
    with FileLock(str(marker) + ".lock"):
        if marker.is_file():
            return Path(json.loads(marker.read_text(encoding="utf-8"))["path"])
        path = build_dataset(root_tmp / "shared-data")
        marker.write_text(json.dumps({"path": str(path)}), encoding="utf-8")
        return path
```

- **Avoid `-n auto` on tiny fast suites:** Process spawn overhead makes xdist slower than
  serial execution for < ~100 pure unit tests. Use `-n auto` on large suites or slow
  integration jobs, and remember xdist requires `coverage.py` `parallel = true` (handled
  automatically by `pytest-cov`).

## Eliminating Flaky Tests (`pytest-randomly`)

- **Randomize test order in CI:** Install `pytest-randomly` so every run executes tests in
  a shuffled order and prints `--randomly-seed=<N>`. Any order-dependent state leak surfaces
  immediately and reproduces deterministically via `pytest --randomly-seed=<N>`.
- **Ban wall-clock sleeps:** Replace `time.sleep(...)` with `time-machine` (for time
  logic), `asyncio.Event` / `threading.Event` (for concurrency sync), or bounded polling
  helpers with short intervals for real external processes.
- **Quarantine, never normalize flakiness:** Never mask flaky tests globally with blanket
  `pytest-rerunfailures`. Reproduce with `--count=50` (`pytest-repeat`), fix the root
  synchronization or isolation defect, and keep retries strictly for genuinely external
  network smoke tests if ever used.
