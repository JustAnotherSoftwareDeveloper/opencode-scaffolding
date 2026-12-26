# Background Work And Lifecycle

Android aggressively terminates background processes and enforces strict battery/Doze
quotas. Design state persistence and background jobs to survive process death and
configuration changes cleanly.

## Process Death And `SavedStateHandle`

- **`ViewModel` survives configuration changes, NOT process death.** Persist minimal
  screen recovery state (selected IDs, search query, active filter tab, Navigation 3
  `rememberNavBackStack` keys) in `SavedStateHandle` (backed by `Parcelable` / primitives
  / `@Serializable`) and rehydrate full entities from Room or repositories on process
  recreation.
- **Never store large lists, bitmaps, or rich graphs in `SavedStateHandle` or `Bundle`:**
  Android's Binder transaction buffer is ~1 MB total across the process and throws
  `TransactionTooLargeException` on oversize bundles.
- Test process-death recovery explicitly (Don't Keep Activities or `ActivityScenario`
  recreation) on critical flows like checkout or multi-step forms.

## Guaranteed Deferrable Work With WorkManager

- **Use WorkManager + `CoroutineWorker` (with `@HiltWorker` when using Hilt)** for any
  work that must finish reliably even after the user leaves the app or reboots the device
  (offline queue sync, analytics/log upload, media processing, periodic cache refresh).
- **Attach explicit `Constraints`:** Declare `NetworkType.CONNECTED` (or `UNMETERED`),
  `setRequiresBatteryNotLow(true)`, and `BackoffPolicy.EXPONENTIAL` so jobs respect
  Doze and App Standby automatically.
- **Enforce uniqueness:** Enqueue sync workers with `enqueueUniqueWork` /
  `enqueueUniquePeriodicWork` (`ExistingWorkPolicy.KEEP` or `REPLACE`) so repeated triggers
  never spawn duplicate overlapping uploads.
- **Return explicit outcomes:** Return `Result.success()`, `Result.retry()` for
  transient network errors (capped by `runAttemptCount`), or `Result.failure()` for
  permanent validation errors. Never launch detached `GlobalScope` jobs from a worker.

## Foreground Services And Lifecycle Limits

- Reserve Foreground Services strictly for user-visible ongoing work (active navigation,
  media playback, ongoing file download/call) with an explicit `foregroundServiceType`
  declared in `AndroidManifest.xml` matching target SDK rules.
- For immediate work tied strictly to an open screen, use `viewModelScope` (not
  WorkManager) so cancellation happens naturally when the user leaves the flow.
