# Networking And Serialization

Keep Android networking resilient to flaky mobile radios, strictly separated from domain
models, and serialized at compile time so R8 Full Mode requires minimal keep rules.

## Client Selection: Ktor Client vs. Retrofit + OkHttp

Preserve the repository's existing HTTP stack:

- **Retrofit + OkHttp (standard Android default):** Mature declarative HTTP interfaces,
  rich interceptor ecosystem (`Authenticator` for token refresh, `HttpLoggingInterceptor`),
  and `retrofit-converter-kotlinx-serialization`.
- **Ktor Client (`ktor-client-okhttp` engine):** Ideal when sharing serialization idioms
  and client conventions with a Ktor 3 backend team, paired with
  `ktor-client-content-negotiation` + `ktor-serialization-kotlinx-json` and `Auth` plugin.
- **Singleton client & explicit timeouts:** Share one `OkHttpClient` / `HttpClient`
  singleton across the app so HTTP/2 connection pooling and TLS session caching work.
  Configure explicit `connectTimeout`, `readTimeout`, and `writeTimeout` ceilings.

## `kotlinx.serialization` DTO Hygiene

- Use **`kotlinx.serialization`** (`@Serializable` + explicit `@SerialName`) instead of
  reflection-heavy Gson (which breaks silently under R8 Full Mode and bypasses Kotlin
  non-null constructors).
- Configure `Json { ignoreUnknownKeys = true; explicitNulls = false; coerceInputValues = true }`
  intentionally so forward-compatible backend fields never crash older app versions.
- Map network DTOs (`NetworkOrder`) to Room entities or domain models inside `:core:data`
  / `:core:network` — never pass network DTOs directly into Compose screens.

## Auth Refresh And Network Error Modeling

- Handle OAuth2 access-token refresh centrally in an OkHttp `Authenticator` (or Ktor
  `Auth` `refreshTokens` block) with synchronized single-flight refresh and a retry cap
  so expired sessions never trigger infinite 401 storms.
- Map transport errors (`IOException`, `HttpException`, `SerializationException`) into
  explicit sealed domain/data outcomes (`NetworkError.Offline`, `Unauthorized`,
  `ServerError`) while always rethrowing `CancellationException`.
- Restrict HTTP body logging interceptors strictly to `debug` builds (never `release`)
  so PII and bearer tokens never leak into production Logcat.
