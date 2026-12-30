# Plugins Directory

This is the global OpenCode V2 plugin directory. It contains only this README; no local `*.ts`/`*.js` files or plugin package directories are installed here. Active package plugins live in `opencode.json` under `"plugins": ["@upstash/context7-opencode"]`.

OpenCode V2 auto-discovers direct `.ts`/`.js` files and immediate plugin package directories under `~/.config/opencode/plugins/` and project `.opencode/plugins/` (configured local paths in `opencode.json` `plugins` must point to a directory such as `./plugins/local`). OpenCode V1 plugins do not run in V2; new or ported plugins must use `Plugin.define({ id, setup })` from `@opencode/plugin`.

The `provider-concurrency.ts` material below is retained strictly as an unported V1 sketch and is not loaded.

## Retained V1 Example Sketch: Provider Concurrency Plugin

The legacy sketch describes `provider-concurrency.ts`, a plugin that limited concurrent V1 `task` tool calls per model provider inside an OpenCode process to keep delegated subagents from overloading a local model server or a paid remote provider.

### Legacy Use

A V2-ported plugin placed under `~/.config/opencode/plugins/` would load automatically without an `opencode.json` entry. Changes to watched plugin files reload automatically in V2; changes to unwatched dependencies or external config files such as `opencode.concurrency.json` may still require `opencode service restart`.

### Configuration

The example plugin read `opencode.concurrency.json` from the same config directory:

```json
{
  "enabled": true,
  "debug": false,
  "mode": "reject",
  "providerLimits": {
    "openrouter": null,
    "ollama": 1
  },
  "agentProviderOverrides": {},
  "agentModelOverrides": {},
  "queueTimeoutMs": null,
  "staleLeaseMs": 600000
}
```

Fields:

- `enabled`: disables all limits when set to `false`.
- `debug`: logs missing or stale lease details with `console.warn`.
- `mode`: `reject` throws immediately when a provider is full; `queue` waits for a slot.
- `providerLimits`: provider to max concurrent subagent calls. Set a provider value to `null` to make that provider explicitly unlimited, for example `{ "openrouter": null }`.
- `agentProviderOverrides`: agent name to provider, for example `{ "worker-md": "ollama" }`.
- `agentModelOverrides`: agent name to model string with provider prefix, for example `{ "worker-md": "ollama/worker-md-local" }`.
- `queueTimeoutMs`: max queue wait before throwing in `queue` mode. Set to `null` for no queue timeout.
- `staleLeaseMs`: age after which a lease can be cleaned up before another same-provider acquire. Set to `0` to disable stale cleanup.

### Legacy Provider Resolution

The V1 sketch intercepted only OpenCode V1's `task` tool (in V2, subagents run through `subagent`). Its provider resolution order was:

1. `args.model` or `args.subagent_model` when it has a `provider/model` prefix.
2. The target agent name from `subagent_type`, `agent`, `subagent`, or `agentName`.
3. `agentModelOverrides[agent]`, parsed as `provider/model`.
4. `agentProviderOverrides[agent]`.

If no provider was found, the provider had no configured limit, or the provider limit was `null`, the call ran without throttling.

### Local Example

Example worker mapping (not current): `worker-md` is not defined in `opencode.json`. The mapping below shows how such an agent would resolve if it existed.

- `worker-md`: `ollama/worker-md-local`, so it would resolve to `ollama`.

An equivalent explicit override would be:

```json
{
  "agentModelOverrides": {
    "worker-md": "ollama/worker-md-local"
  }
}
```

### Limitations

The retained V1 sketch documents these limitations:

- Limits are process-local. They do not coordinate across multiple OpenCode processes or terminals.
- It did not intercept direct provider API calls; it only gated V1 `task` tool execution (`tool.execute.before`/`after`). Porting it to V2 requires `Plugin.define` and targeting `subagent`.
- This is a concurrency guard, not a token, billing, health-check, or provider rate-limit scheduler. Provider limits are defense-in-depth; they complement orchestrator-level lifecycle policies like one-worker-at-a-time execution but do not replace them.
