# Android Signing, AAR, And Release

Android release builds carry irreversible signing, artifact format, and store-distribution
consequences. Separate buildable release verification from authorized store or registry
publication.

## Release Signing Hygiene

- **Never commit keystores (`.jks`, `.keystore`), passwords, or service-account JSON
  keys to Git.** Add `*.jks`, `*.keystore`, and local signing properties to `.gitignore`.
- **Read signing credentials from environment variables or untracked CI secrets** via
  Gradle `providers.environmentVariable(...)` (Configuration Cache safe):
  - `KEYSTORE_FILE`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`.
- **Debug fallback for local release verification:** Allow local developers to verify R8
  minification (`assembleRelease` / `benchmark`) without production keys only through an
  explicit non-production build type (`benchmark` or local debug signing), never by
  silently signing a production Play Store artifact with the debug key.
- **Play App Signing:** Use Google Play App Signing with a dedicated upload key so the
  Play-managed app signing key never leaves Google's infrastructure and upload keys can
  be rotated safely.

## AAB vs. APK Packaging

- **Android App Bundle (`.aab`, `./gradlew bundleRelease`):** Mandatory default for
  Google Play distribution. Enables Play Dynamic Delivery (ABI, density, and language
  splits) and ships the R8 `mapping.txt` and native debug symbols cleanly.
- **APK (`./gradlew assembleRelease` / `assembleDebug`):** Use for sideloading,
  enterprise MDM distribution, QA device testing, or `bundletool` local split validation.
- **Retain R8 mapping files:** Archive `build/outputs/mapping/release/mapping.txt` for
  every release build (or upload automatically via Play / crash-reporting tooling) so
  production stack traces remain symbolicated.

## Android AAR Library Publishing

When publishing an Android library module (`com.android.library`):

- Configure `android { publishing { singleVariant("release") { withSourcesJar() } } }`
  (or `multipleVariants` only when flavor dimensions are truly public).
- Use `com.vanniktech.maven.publish` (`0.37+` for Gradle 9+) for Maven Central Portal
  publication, or Gradle's `maven-publish` plugin for internal artifact registries.
- Enable `kotlin { explicitApi() }`, KGP `abiValidation` (`./gradlew checkKotlinAbi`),
  and ship scoped `consumerProguardFiles("consumer-rules.pro")` plus optional library
  Baseline Profiles.

## Release Authorization Boundary

- Freely run non-publishing verification locally and in CI (`./gradlew assembleRelease`,
  `./gradlew bundleRelease` with test signing, `./gradlew publishToMavenLocal`,
  `./gradlew checkKotlinAbi`).
- **Never publish to Google Play, Firebase App Distribution, or Maven Central Portal**
  (`./gradlew publishToMavenCentral`, Play Publisher tasks, or store CLI uploads) without
  explicit user authorization for that release.
