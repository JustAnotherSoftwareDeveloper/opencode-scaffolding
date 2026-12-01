# Reference Index

Choose the route by the question it answers; each route names its discriminating clue
and the section that resolves it.

- **Which interpreter ran, and which copy of the code did it import?** Clue: a test
  passes in the checkout while the installed package fails, or `__file__` names the
  repository.
  [Runtime And Importability § Interpreter And sys.path Order](runtime-and-importability.md#interpreter-and-syspath-order)
- **Is a requirement for consumers, for development, or only for the local
  environment?** Clue: a lock is stale, a group changes the lock, or a sync adds
  packages nobody declared.
  [Dependency Declarations And Resolution § Declaration, Resolved Graph, Lock, Installed State](dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state)
- **What did a check cover, and what does a clean result leave unchecked?** Clue: a
  command passed while a changed file was never analyzed, or a strict mode was assumed
  to check everything.
  [Quality Scope And Check Effects § A Green Exit And The Selected Program](quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program)
- **What does a collected set, a passing run, or a coverage percentage establish?**
  Clue: a green run is read as proof, a percentage moves without a source edit, or a
  percentage is compared across modes or providers.
  [Test Evidence And Coverage § The Three Claims A Test Run Supports](test-evidence-and-coverage.md#the-three-claims-a-test-run-supports)
- **Which source supplied a value, and can that value reach an output?** Clue: a
  setting is missing or defaulted, or a masked value still appears in a log, error, or
  artifact.
  [Configuration, Secrets, And Data Boundaries § The Environment Mapping: Captured Once, Exported On Mutation](configuration-secrets-and-data-boundaries.md#the-environment-mapping-captured-once-exported-on-mutation)
- **Which surface produced an output, and why is a record duplicated or incomplete?**
  Clue: one event appears twice, a custom field disappears, or a library takes over
  application output.
  [Logging And Records § Propagation And The Handler Chain](logging-and-records.md#propagation-and-the-handler-chain)
- **Did the work run in parallel, stop, or still complete?** Clue: `await` was read as
  parallelism, a cancellation was expected to roll back an effect, or shutdown returned
  before the work did.
  [Async Tasks And Cancellation § Cancellation At An Await](async-tasks-and-cancellation.md#cancellation-at-an-await)
- **What may a consumer rely on, and what does a deprecation actually signal?** Clue: a
  declared type is treated as a runtime check, an exported name or `__all__` entry is
  about to change, or a deprecation warning was assumed to be visible.
  [API Contracts And Deprecation § What A Public Promise Covers](api-contracts-and-deprecation.md#what-a-public-promise-covers)

## Applicability

Each claim holds only for its named tool, version, mode, and evidence type.

## Boundaries

This index is a routing surface only. It answers nothing and states no mechanism. Every
route is a reading pointer; it grants no operation, tool, edit, permission, sequence,
approval, or completion authority.
