# Local Storage And Offline-First

Make local storage the **Single Source of Truth (SSOT)** so screens render immediately
from disk, survive flaky networks, and update reactively when background sync completes.

## Offline-First Repository Pattern

- UI layers observe **`Flow<DomainModel>` backed directly by Room (or DataStore)** —
  never return raw one-shot network responses directly to UI state when data belongs in
  local cache.
- Synchronization writes remote responses into Room inside a single database transaction
  (`database.withTransaction { ... }`), and Room's reactive `Flow` emits the updated
  snapshot automatically to active collectors.
- Map Room `@Entity` rows to pure domain models inside `:core:data` so `:feature:*` and
  `:core:domain` never import `androidx.room.*`.

## Room + KSP2 And Safe Migrations

- **Wire Room with KSP2** (`ksp(libs.room.compiler)`) and enable schema export in
  `build.gradle.kts` (`room { schemaDirectory("$projectDir/schemas") }`), committing the
  exported JSON schemas to Git.
- **Never ship `fallbackToDestructiveMigration()` in production builds** for user-owned
  data — write tested `AutoMigration` specs or explicit `Migration(from, to)` classes and
  verify every version hop with Room's `MigrationTestHelper`. Treat destructive schema
  wipes on persisted user databases as a hard blocker unless explicitly approved.
- **DAO design:** Return `Flow<List<T>>` for observable queries, mark one-shot writes
  `suspend`, annotate multi-table `@Relation` reads with `@Transaction`, and index
  frequently filtered/joined foreign-key columns (`@Index`) to prevent full table scans.

## DataStore Replacing `SharedPreferences`

- **Use Jetpack DataStore** (never `SharedPreferences`, which performs synchronous disk
  I/O on the main thread and lacks transactional error signaling):
  - **Preferences DataStore:** Small key-value settings (theme, onboarding flags, feature
    toggles).
  - **Proto DataStore (or `kotlinx.serialization` custom `Serializer`):** Typed structured
    user settings with schema safety.
- Create one singleton `DataStore` instance per file (via Hilt `@Singleton`) — opening
  multiple `DataStore` instances against the same file throws `IllegalStateException`.
- Store large collections and relational data in Room; reserve DataStore for small
  preferences and typed settings.
