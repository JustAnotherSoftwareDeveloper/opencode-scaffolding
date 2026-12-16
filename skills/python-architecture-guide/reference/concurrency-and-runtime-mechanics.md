# Concurrency And Runtime Mechanics

Non-obvious CPython concurrency, context-propagation, and import-resolution mechanics that
cause subtle production failures when misunderstood.

## Asyncio Event Loop, Backpressure, And Cancellation

- **Single-threaded cooperative loop:** Every `async def` coroutine shares one thread until
  it hits an `await`. Any synchronous network call, disk I/O, slow JSON/XML parse, or CPU
  loop freezes all concurrent requests. Enable `asyncio.run(main(), debug=True)` in
  staging/dev to log callbacks blocking the loop past 100ms.
- **Structured concurrency with `asyncio.TaskGroup`:** Prefer `TaskGroup` over
  `asyncio.gather()` (which leaves sibling tasks orphaned unless explicitly managed) and
  bare `asyncio.create_task()` (CPython stores only a weak reference to tasks; an
  unreferenced task can be garbage-collected mid-execution and drop exceptions). If you
  must spawn a background task outside a `TaskGroup`, store it in a `set[asyncio.Task[Any]]`
  and attach `task.add_done_callback(tasks.discard)`.
- **Bound concurrency with `asyncio.Semaphore`:** Never spawn unbounded fan-out tasks over
  a user-sized list (`[tg.create_task(fetch(u)) for u in 10_000_urls]`). Gate concurrent
  work with `async with semaphore:` (or bounded `asyncio.Queue(maxsize=...)`) to apply
  backpressure and protect connection pools.
- **`CancelledError` and `task.uncancel()`:** `CancelledError` inherits from
  `BaseException`. Catch it only for cleanup and always re-raise. Never call
  `task.uncancel()` manually unless writing a low-level cancellation scope (like
  `asyncio.timeout()`), because mismatched cancel counts break `TaskGroup` unwinding.

## Threads, Processes, `contextvars`, And Shutdown Traps

- **`asyncio.to_thread()` vs. `loop.run_in_executor()`:**
  - `asyncio.to_thread(fn, *args)` **automatically copies the current `contextvars.Context`**
    into the worker thread (preserving OpenTelemetry spans and `structlog.contextvars`),
    whereas raw `loop.run_in_executor(pool, fn, *args)` does **not** — you must wrap with
    `contextvars.copy_context().run` when using custom executors.
  - **Cancelling a `to_thread` / `run_in_executor` awaitable does NOT kill the underlying
    worker thread:** The Python thread keeps running to completion, and `asyncio.run()`
    waits for the default threadpool executor to shut down before exiting. Design offloaded
    work with explicit timeouts or cooperative stop events.
- **CPU-bound workloads:** Use `ProcessPoolExecutor` (or Python 3.14+
  `InterpreterPoolExecutor`) for CPU-bound work under the GIL. Note that Python 3.14
  shifted default POSIX multiprocessing start methods away from `fork` (which is unsafe in
  multithreaded/async processes) toward `forkserver`/`spawn` — keep worker payloads
  picklable and explicit.
- **Free-threaded Python (`3.13t` / `3.14t`, PEP 703/779):** Do not assume the GIL makes
  shared mutable state thread-safe. Protect shared structures with `threading.Lock` or use
  immutable data / queues so code stays safe on free-threaded builds.

## CPython Import Resolution And `sys.path` Mechanics

- **`sys.path` and safe-path flags:** Standard `python script.py` prepends the script
  directory (or `""` for `-m`/interactive) to `sys.path[0]`, allowing local files to shadow
  stdlib or installed packages. Run production entrypoints and Docker import smoke tests
  with **`python -I`** (isolated mode) or **`python -P`** / `PYTHONSAFEPATH=1` to omit
  unsafe working-directory entries.
- **`src/` vs. flat layout shadowing:** In a flat layout (`my_pkg/` at repo root), running
  `pytest` from the repo root imports the checkout copy instead of the installed package,
  hiding missing `package_data`, broken entry points, and missing `py.typed`. A `src/`
  layout forces imports through the installed environment.
- **Compiled extensions take precedence over `.py` files:** CPython's
  `importlib._bootstrap_external._get_supported_file_loaders()` checks
  `ExtensionFileLoader` (`.so`/`.pyd`) **before** `SourceFileLoader` (`.py`). A stale
  compiled `.so` left beside a `.py` file silently shadows your Python edits.
- **PEP 420 namespace package poisoning:** Namespace packages omit `__init__.py` so
  multiple distributions can contribute portions (`acme.auth`, `acme.billing`). If **any**
  portion accidentally ships an `__init__.py`, Python turns it into a regular package and
  silently hides every other portion on `sys.path`.
- **`sys.modules` partial-failure rule:** If importing `a` imports `b` cleanly and then
  raises halfway through `a`, Python removes `a` from `sys.modules` — but `b` (and any
  side effects `a` executed before raising) stays cached in `sys.modules`.
- **Package data and metadata at runtime:** Never build paths relative to `__file__` (breaks
  under zipapps/frozen builds) and never use deprecated `pkg_resources`. Load packaged
  assets via **`importlib.resources.files("pkg.data").joinpath("schema.json")`** (use
  `as_file(...)` if an OS file path is required) and inspect installed package versions or
  plugin entry points via **`importlib.metadata`**.
- **Detecting active venvs:** Compare `sys.prefix != sys.base_prefix` (virtual env active)
  and inspect `sys.executable` + `pkg.__file__` whenever import behavior surprises you.
