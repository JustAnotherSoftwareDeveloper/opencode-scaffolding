# CRDs, Versioning, And Webhooks

Design CustomResourceDefinitions (CRDs) for safe multi-release schema evolution,
preferring in-API-server CEL validation over admission webhooks whenever stateless
rules suffice.

For `controller-gen` manifest generation and CI drift enforcement, load
`go-tooling-guide` and see `go-tooling-guide -> reference/codegen-sqlc-buf-and-kubebuilder.md`.
For `envtest` webhook wiring and `kind` `cert-manager` checks, load `go-testing-guide`
and see `go-testing-guide -> reference/cloud-native-envtest-and-kind.md`.

## CRD API Versioning Lifecycle

Follow Kubernetes API stability conventions from the first CRD commit:

- **`v1alpha1`:** Experimental schema; fields may be renamed or reshaped, and the API
  may be disabled by default. Document that zero-downtime upgrades are not guaranteed.
- **`v1beta1`:** Feature-complete schema under production soak; breaking changes require
  a documented deprecation period and lossless conversion to the successor version.
- **`v1`:** Stable contract. Never remove fields, narrow accepted enums/ranges, or
  change field semantics in place. Add optional fields with safe defaults, or introduce
  `v2` with a conversion webhook.
- **Single storage version invariant:** Exactly one version per CRD carries
  `+kubebuilder:storageversion` (`storage: true`) at any time. All other active
  versions must be `served: true, storage: false` until existing `etcd` objects have
  been migrated to the new storage version.

## Prefer CEL Validation Over Validating Webhooks

Modern Kubernetes evaluates Common Expression Language (CEL) rules directly inside
`kube-apiserver` with zero network hops, zero webhook TLS certificates, and zero
availability coupling to the operator pod. Use `+kubebuilder:validation:XValidation`
for:

- **Cross-field invariants:** Mutual exclusivity, conditional required fields, and
  discriminated-union checks (`self.mode == 'tls' ? has(self.secretRef) : true`).
- **Immutability and monotonic transition rules:** Compare `self` against `oldSelf`
  for update validation without writing a webhook:

```go
// +kubebuilder:validation:XValidation:rule="self.storageClass == oldSelf.storageClass",message="storageClass is immutable"
// +kubebuilder:validation:XValidation:rule="self.replicas >= oldSelf.replicas || self.allowScaleDown",message="scale-down requires allowScaleDown=true"
type ClusterSpec struct {
	StorageClass   string `json:"storageClass"`
	Replicas       int32  `json:"replicas"`
	AllowScaleDown bool   `json:"allowScaleDown,omitempty"`
}
```

- **Respect CEL cost budgets:** Keep rules O(n) over bounded lists (pair with
  `+kubebuilder:validation:MaxItems`) so `kube-apiserver` accepts the CRD without
  exceeding static expression cost limits.
- **Reserve validating webhooks for stateful checks:** Introduce a validating admission
  webhook only when validation requires inspecting other cluster resources, calling an
  external policy engine, or verifying cryptographic signatures CEL cannot evaluate.

## Hub-And-Spoke Conversion Webhooks

When serving multiple CRD versions (`v1alpha1` and `v1`), implement the **hub-and-spoke**
pattern in `controller-runtime`:

- **Designate one hub version** (typically the storage version, `v1`) implementing
  `conversion.Hub`, and implement `ConvertTo(dst conversion.Hub)` /
  `ConvertFrom(src conversion.Hub)` on every spoke version (`v1alpha1`, `v1beta1`).
- **Guarantee lossless round-trips:** Converting `v1 -> v1alpha1 -> v1` must preserve
  fields that only exist in `v1` (for example, by stashing unmapped fields in a
  versioned annotation during down-conversion and restoring them on up-conversion).
  Fuzz round-trip conversions in unit tests so client edits via an older API version
  never silently erase newer fields.
- **Retire old storage versions safely:** Before removing a deprecated version from the
  CRD, re-write every stored CR (via a storage-version migrator or patched read/write
  pass) so `etcd` holds zero objects serialized under the removed version, then remove
  the version from `status.storedVersions`.

## Admission Webhook Reliability And Certificate Rotation

Admission webhooks sit directly in the `kube-apiserver` request path; a misconfigured
webhook can deadlock cluster upgrades or pod scheduling:

- **Failure policy and timeouts:**
  - Use `failurePolicy: Fail` for security-critical validation and CRD conversion
    webhooks; consider `failurePolicy: Ignore` only for non-critical advisory mutations
    where availability outranks strict enforcement.
  - Keep webhook `timeoutSeconds` short (typically `5`–`10s`) and keep handler logic
    in-memory or cache-backed so webhooks never stall API server requests.
  - Set `sideEffects: None` (required for `admissionregistration.k8s.io/v1` dry-run
    support) and `reinvocationPolicy: IfNeeded` on mutating webhooks that must observe
    changes from peer mutators.
- **Prevent bootstrap deadlocks with `namespaceSelector`:** Exclude `kube-system` and
  the operator's own deployment namespace from broad pod/workload webhooks so the
  operator can always schedule, pull images, and recover even when its own webhook
  replicas are down.
- **Automated webhook TLS rotation:** Never ship static self-signed certs baked into
  CRDs or webhook manifests. In Kubernetes, default to `cert-manager` (`Certificate` +
  `cert-manager.io/inject-ca-from` annotation) paired with `controller-runtime`'s
  `certwatcher` (which reloads mounted secret files automatically on rotation). Where
  `cert-manager` is unavailable, run an explicit cert-rotation controller (`cert-controller`)
  that rotates leaf certs and patches `caBundle` before expiry.

## Least-Privilege RBAC Markers

Drive `ClusterRole` / `Role` manifests exclusively from `+kubebuilder:rbac` markers
placed beside the controller that uses each permission:

- **Scope tightly:** Request exact API groups, resources, and verbs (`get;list;watch`
  on read-only dependencies; never wildcard `*` on resources or verbs).
- **Separate subresources:** Grant `update;patch` on `widgets/status` and
  `widgets/finalizers` independently from core `widgets` permissions.
- **Prefer namespace-scoped `Role` when single-namespace:** For tenant-scoped
  operators, bind a `Role`/`RoleBinding` in watched namespaces instead of a
  cluster-wide `ClusterRole` (keeping only CRD/webhook permissions cluster-scoped if
  needed).
