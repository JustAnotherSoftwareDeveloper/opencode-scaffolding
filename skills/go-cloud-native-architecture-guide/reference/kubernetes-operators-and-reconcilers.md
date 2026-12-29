# Kubernetes Operators And Reconcilers

Architect Kubernetes controllers and operators with **Kubebuilder v4** and
**`sigs.k8s.io/controller-runtime`** as resilient, level-based state machines that
converge cluster state safely across restarts, informer resyncs, and API conflicts.

For code-level `Reconcile` idioms (`DeepCopy` snapshots, `Status().Patch`, `logf`),
load `go-style-guide` and see `go-style-guide -> reference/cloud-native-and-systems-style.md`.
For `envtest` and `kind` verification (plus `Ginkgo`/`Gomega` brownfield parity), load
`go-testing-guide` and see `go-testing-guide -> reference/cloud-native-envtest-and-kind.md`.

## `controller-runtime` And `client-go` Lockstep

`sigs.k8s.io/controller-runtime` maintains a **strict 1:1 minor-version lockstep** with
Kubernetes client libraries (`k8s.io/api`, `k8s.io/apimachinery`, `k8s.io/client-go`,
`k8s.io/apiextensions-apiserver`). Treat these modules as one atomic dependency unit:
pinning mismatched minor tracks breaks informer reflection, scheme registration, and
CRD validation behavior. Delegate the upgrade procedure and `Makefile` asset alignment
to `go-tooling-guide -> reference/k8s-manifests-and-operator-packaging.md`.

## Level-Based Idempotent Reconciliation

Kubernetes watch streams coalesce, drop, and replay events. Design every reconciler to
inspect **current observed state** against **current desired spec** on every invocation
rather than relying on edge transitions ("created" vs. "updated"):

- **Single convergent control flow:** Every reconcile computes the full desired child
  resources and external state, applies only minimal diffs (for example, via
  `controllerutil.CreateOrUpdate` or Server-Side Apply with an explicit field manager),
  and returns without assuming prior reconciles succeeded completely.
- **Tolerate duplicate delivery:** Re-running `Reconcile` twice with identical cluster
  state must produce zero writes to `etcd` (no perpetual `ResourceVersion` churn or
  reconcile storms).
- **Avoid mutating `.Spec` from the controller:** Treat `.Spec` as user-owned intent
  and `.Status` as controller-owned observation. Defaulting belongs in CRD OpenAPI
  defaults or a mutating webhook, never inside `Reconcile`.

## Status Subresources And Conditions

Enable `+kubebuilder:subresource:status` on every CRD so updates to `.Status` never
bump `.metadata.generation` and RBAC can grant status-update permissions separately
from spec mutations:

- **Report `ObservedGeneration`:** Record `obj.Status.ObservedGeneration = obj.Generation`
  once the controller has observed the latest spec so callers know whether status
  reflects their recent edit.
- **Use standard `metav1.Condition` slices:** Track lifecycle state with
  `meta.SetStatusCondition` (`Ready`, `Progressing`, `Degraded`, `Available`) rather
  than ad-hoc string enums alone; standard conditions integrate with `kubectl wait` and
  GitOps health checks.
- **Patch status only on semantic change:** Compare a pre-reconcile snapshot against
  the updated status before calling `r.Status().Patch` to avoid unnecessary API server
  write pressure.

## Finalizers And External Resource Cleanup

Use finalizers **only** when deleting a CR requires cleanup outside Kubernetes
garbage collection (cloud load balancers, DNS records, external databases, or
cross-namespace resources):

- **Add before creating external side effects:** Persist the finalizer on the CR before
  provisioning external resources so a sudden deletion cannot orphan unrecorded assets.
- **Reverse-order deletion sequence:**
  1. Check `!obj.DeletionTimestamp.IsZero()`.
  2. If the controller's finalizer is absent, return immediately.
  3. Execute idempotent external cleanup (treating "already deleted" responses as
     success).
  4. Remove the finalizer via `controllerutil.RemoveFinalizer` and patch the object.
- **Prevent stuck namespaces:** Never block finalizer removal indefinitely on an
  unreachable external system without emitting a clear Kubernetes `Event` and condition;
  provide a documented escape path or bounded retry for permanently deleted external
  accounts.

## `OwnerReference` Versus Cross-Namespace Ownership

- **Same-namespace resources (`Owns`):** Set controller ownership via
  `ctrl.SetControllerReference(owner, child, r.Scheme)` and watch children with
  `.Owns(&appsv1.Deployment{})`. Kubernetes garbage collection then cascade-deletes
  owned children automatically when the parent CR is removed.
- **Cross-namespace and cluster-scoped rules:** Kubernetes forbids a namespaced object
  from owning a resource in a different namespace or a cluster-scoped resource (the GC
  controller deletes invalid cross-namespace references immediately). For
  cross-namespace or cluster-scoped dependents, track ownership via well-known labels
  or annotations, watch them with `.Watches(..., handler.EnqueueRequestsFromMapFunc(...))`,
  and clean them up explicitly through a finalizer on the primary CR.

## Informer Cache Versus Live `APIReader` Reads

By default, `mgr.GetClient()` reads from the in-memory informer cache and writes directly
to the API server:

- **Embrace cache reads on the hot path:** Informer caches eliminate `etcd` read
  amplification and are fast, but they are eventually consistent—a resource created at
  the end of one reconcile may not appear in the cache milliseconds later. Return and
  rely on watch events (or idempotent `AlreadyExists` handling) rather than polling.
- **Scope cache memory aggressively:** In large clusters, an unfiltered cluster-wide
  watch of `Secret`, `ConfigMap`, or `Pod` can OOM an operator. Constrain
  `cache.Options` (`DefaultNamespaces`, `ByObject` label/field selectors, or a
  `Transform` function that strips `ManagedFields` and unused annotations) and use
  `mgr.GetFieldIndexer().IndexField` for fast indexed lookups.
- **Reserve `mgr.GetAPIReader()` for rare strong-consistency checks:** Use the uncached
  `APIReader` only when a startup check, one-off migration, or webhook genuinely needs
  a live quorum read from `kube-apiserver` without warming a cluster-wide informer.

## Leader Election, Requeue Rates, And Predicate Filtering

- **Leader election:** Enable `LeaderElection: true` with a unique `LeaderElectionID`
  and `leases` (`coordination.k8s.io`) lock for HA active-passive deployments. Set
  `LeaderElectionReleaseOnCancel: true` only when the process exits cleanly after
  stopping all workers; never run active reconcilers after losing leadership.
- **Rate-limited requeues:**
  - Return a non-nil `error` for transient failures so `workqueue` applies exponential
    backoff automatically.
  - Return `ctrl.Result{RequeueAfter: d}, nil` for expected periodic drift checks or
    waiting on external asynchronous provisioning—avoid tight fixed-interval polling
    shorter than a few seconds.
  - Set `controller.Options{MaxConcurrentReconciles: n}` only after confirming
    reconciler handlers and external clients are concurrency-safe (the workqueue
    already guarantees at most one active reconcile per `NamespacedName`).
- **Predicate filtering:** Attach `predicate.GenerationChangedPredicate{}` (or
  `predicate.Or(predicate.GenerationChangedPredicate{}, predicate.AnnotationChangedPredicate{})`)
  to primary watches so status-only updates do not trigger redundant reconcile loops.
  Keep `Owns` watches open to child status changes when parent readiness depends on
  child rollout health.
