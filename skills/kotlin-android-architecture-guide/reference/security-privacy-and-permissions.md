# Security, Privacy, And Permissions

Mobile devices are hostile, untrusted client environments — never ship secrets in the
APK, minimize permissions, and validate every external IPC and deep-link input.

## Secrets, Storage, And Android Keystore

- **Never embed private API secrets or signing keys in `BuildConfig`, `res/values`, or
  assets:** Anything shipped inside an APK/AAB can be trivially extracted. Keep
  privileged secrets on your backend and authenticate the mobile client with short-lived
  OAuth2/OIDC tokens (PKCE) or Play Integrity attestation.
- **Protect local sensitive data with Android Keystore:** Encrypt sensitive tokens stored
  in DataStore using keys generated in Android Keystore (AES-GCM via `KeyStore` /
  Tink `AndroidKeysetManager`). Never write tokens or PII to plaintext `SharedPreferences`,
  external storage, or Logcat.
- **Disable cloud backup for sensitive files:** Configure `android:dataExtractionRules`
  and `android:fullBackupContent` explicitly so auth tokens and sensitive databases are
  excluded from unencrypted backups.

## Network And IPC Boundaries

- **Enforce HTTPS via `network_security_config.xml`:** Keep `cleartextTrafficPermitted="false"`
  in production and allow cleartext/custom CAs only in `debug` overrides if needed for
  local emulator testing.
- **Explicit `android:exported` and intent validation:** Set `android:exported="false"`
  on every internal `Activity`, `Service`, `BroadcastReceiver`, and `ContentProvider`.
  For exported entry points and verified **Android App Links**, treat every `Intent`
  extra and URI parameter as untrusted input — validate schemes, hosts, paths, and auth
  state before navigating.
- **WebView hardening (when unavoidable):** Keep JavaScript disabled unless strictly
  required, never enable `allowFileAccessFromFileURLs`, and restrict navigation to an
  explicit HTTPS allowlist.

## Permissions And Privacy Hygiene

- **Request runtime permissions in context, never on cold launch:** Explain user value
  before requesting dangerous permissions, handle permanent denial gracefully with a
  Settings fallback, and prefer privacy-preserving system pickers (**Photo Picker**,
  Storage Access Framework / **Scoped Storage**) that require zero broad storage
  permissions.
- Request only the minimum permission set required for the feature and strip unused
  transitive manifest permissions (`tools:node="remove"`) before release.
