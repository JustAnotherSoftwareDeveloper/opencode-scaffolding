# Cloud-Native Envtest And Kind

Test Kubernetes operators, reconcilers, CRDs, and admission webhooks deterministically
with stdlib `testing` + `envtest` for fast control-plane integration and `kind` for
real-cluster verification, while preserving full `Ginkgo`/`Gomega` parity in brownfield
Kubebuilder repositories.

## Greenfield Default: Stdlib `testing` With `envtest`

For greenfield Kubernetes operators built with Kubebuilder v4 and
`sigs.k8s.io/controller-runtime`, default to stdlib `testing` paired with
`sigs.k8s.io/controller-runtime/pkg/envtest`. Stdlib `testing` integrates natively with
`go test -race`, `t.Parallel()`, `t.Context()`, IDE subtest runners, and `-json` CI
tooling without adding a parallel DSL.

- **Bootstrap `envtest` once per package in `TestMain`:** Starting local `etcd` and
  `kube-apiserver` takes ~2–5 seconds. Start one `envtest.Environment` in `TestMain`
  (pointing `CRDDirectoryPaths` at `config/crd/bases`), register your API scheme, and
  tear down with `testEnv.Stop()` before exiting.
- **Allocate a unique namespace per test:** Create a generated namespace
  (`GenerateName: "test-"`) inside each `t.Run` test and scope all test resources to
  that namespace so tests run safely in parallel against the shared `envtest` API server.
- **Drive assertions with bounded polling:** Reconcilers run asynchronously behind
  informer caches. Poll API state with `wait.PollUntilContextTimeout` from
  `k8s.io/apimachinery/pkg/util/wait` rather than fixed `time.Sleep`:

```go
func waitForReady(t *testing.T, c client.Client, key client.ObjectKey) {
	t.Helper()
	err := wait.PollUntilContextTimeout(t.Context(), 50*time.Millisecond, 10*time.Second, true,
		func(ctx context.Context) (bool, error) {
			var obj v1alpha1.Widget
			if err := c.Get(ctx, key, &obj); err != nil {
				return false, client.IgnoreNotFound(err)
			}
			return meta.IsStatusConditionTrue(obj.Status.Conditions, "Ready"), nil
		},
	)
	if err != nil {
		t.Fatalf("widget %s did not reach Ready: %v", key, err)
	}
}
```

- **Test both direct `Reconcile` calls and live `ctrl.Manager` loops:** Direct calls to
  `reconciler.Reconcile(ctx, req)` validate branch logic, idempotency, error requeues,
  and fake external clients deterministically; full `ctrl.Manager` tests verify watches,
  indexes, predicates, status subresources, and RBAC/field-indexer wiring.

## `setup-envtest` And Air-Gapped `-i` Caching

Manage `etcd`, `kube-apiserver`, and `kubectl` binaries declaratively with
`sigs.k8s.io/controller-runtime/tools/setup-envtest` (aligned to the repository's
`controller-runtime` / `client-go` minor version):

```sh
# Online CI / developer setup exporting KUBEBUILDER_ASSETS
KUBEBUILDER_ASSETS="$(go tool setup-envtest use 1.38.x -p path)" \
  go test -race ./...

# Air-gapped / offline CI using pre-cached binaries only (-i disables network lookup)
KUBEBUILDER_ASSETS="$(go tool setup-envtest use 1.38.x -i -p path)" \
  go test -race ./...
```

- **Pin the Kubernetes minor track matching `client-go`:** Keep the `setup-envtest`
  version track aligned with the `k8s.io/client-go` minor version in `go.mod` so CRD
  CEL validation and OpenAPI schema semantics match the target cluster.
- **Avoid implicit network fetches in restricted CI:** Pre-populate the `setup-envtest`
  store directory (or bake binaries into the CI runner image) and pass `-i` (`--installed`
  / `ENVTEST_INSTALLED_ONLY=true`) so hermetic builds fail fast instead of hanging on
  egress firewalls.

## Critical `envtest` Gotchas

`envtest` runs **only** `etcd` and `kube-apiserver`—it does **not** run
`kube-controller-manager`, `kube-scheduler`, or `kubelet`. Account for these behavioral
gaps in every test design:

- **No `OwnerReference` garbage collection:** Deleting a parent CR in `envtest` does
  **not** cascade-delete owned Deployments, ConfigMaps, or child CRs. Assert that the
  reconciler sets the exact `metav1.OwnerReference` (`Controller`, `BlockOwnerDeletion`,
  `UID`, `APIVersion`, `Kind`) on child objects, and verify actual cascade deletion in
  `kind` e2e tests.
- **Deleted namespaces stay `Terminating` forever:** Without the namespace controller,
  `client.Delete(ctx, ns)` transitions a namespace to `Terminating` and never reclaims
  it. Never delete and recreate a fixed namespace name between tests; always generate a
  fresh unique namespace per test.
- **No Pod scheduling or Job completion:** Creating a `Deployment`, `Job`, or `Pod` in
  `envtest` persists the spec in `etcd`, but no controller updates `.status.readyReplicas`
  or transitions pod phases. In `envtest`, simulate downstream status updates explicitly
  via `c.Status().Update(...)` when testing reconciler reactions to workload health.
- **Admission webhooks require explicit TLS and `WebhookInstallOptions`:** Wire
  `WebhookInstallOptions.Paths` on `envtest.Environment`, start `ctrl.Manager` with the
  generated cert directory and port (`LocalServingHost`, `LocalServingPort`), and wait
  for the webhook TCP listener to accept TLS connections before sending test requests.
- **Finalizer teardown discipline:** When testing finalizers in `envtest`, verify that
  deletion sets `DeletionTimestamp`, triggers cleanup, removes the finalizer, and allows
  the object to disappear (`apierrors.IsNotFound`) rather than leaving stuck objects.

## End-To-End Verification With `kind`

Use `kind` (Kubernetes IN Docker) behind `//go:build e2e` to verify everything `envtest`
cannot simulate: real `OwnerReference` garbage collection, RBAC `ClusterRole` /
`Role` denials, Pod security standards (`restricted`), leader election failover,
webhook `cert-manager` / CA bundle injection, and rolling upgrades:

```sh
kind create cluster --name operator-e2e
docker build -t example.com/operator:e2e .
kind load docker-image example.com/operator:e2e --name operator-e2e
make deploy IMG=example.com/operator:e2e
go test -tags=e2e -timeout=15m -v ./test/e2e/...
```

- **Dump cluster diagnostics on failure:** On e2e failure, collect operator pod logs,
  `kubectl describe` output, and Kubernetes events into test logs so CI failures are
  diagnosable without re-running interactively.
- **Report `PARTIAL` when cluster or `envtest` assets are unavailable:** If Docker,
  `kind`, or `KUBEBUILDER_ASSETS` binaries are absent in the current workspace, never
  claim `COMPLETE`; report `PARTIAL` with exact unexecuted suites.

## `Ginkgo` And `Gomega` Brownfield Parity

Kubebuilder v4 scaffolds `Ginkgo`/`Gomega` suites by default. Preserve existing
`Ginkgo`/`Gomega` suites in brownfield repositories unless migration to stdlib
`testing` is explicitly requested:

- **Use `BeforeSuite` / `AfterSuite` for `envtest` lifecycle** and `DeferCleanup` so
  control-plane teardown executes reliably even when setup fails mid-way.
- **Pass `ctx` and explicit timeouts to `Eventually` and `Consistently`:**

```go
Eventually(func(g Gomega) {
	var obj v1alpha1.Widget
	g.Expect(k8sClient.Get(ctx, key, &obj)).To(Succeed())
	g.Expect(meta.IsStatusConditionTrue(obj.Status.Conditions, "Ready")).To(BeTrue())
}).WithContext(ctx).WithTimeout(10 * time.Second).WithPolling(100 * time.Millisecond).Should(Succeed())
```

- **Use inner `g Gomega` assertions inside `Eventually`:** Calling outer `Expect(...)`
  inside an `Eventually` closure aborts the test immediately on the first transient
  mismatch instead of retrying.
- **Run `Ginkgo` suites under `-race`:** Execute `go test -race ./...` (or
  `ginkgo -r --race`) so Kubebuilder controller tests receive the same data-race
  protection as stdlib `testing` suites.
