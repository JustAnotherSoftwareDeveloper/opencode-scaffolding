# Tool Routing And Query Strategy

Use only the tools actually exposed in the current session. Never infer tool availability from config files, and never fabricate results when a tool is unavailable.

## Route By Source Type

Choose the highest-signal source channel first rather than running generic web queries for everything:

- **Library, SDK, or framework APIs and versioned docs:** Use `context7` (resolve library ID, then query docs) when exposed, or fetch the official documentation directly via Exa or `webfetch`. Always verify the library version matches the user's target version.
- **Open-source repository architecture, design, or implementation behavior:** Use `deepwiki` when exposed to inspect repository docs and code structure directly, or inspect the upstream repository pages/source files directly.
- **Broad web discovery, standards, RFCs, benchmarks, release notes, Linux/OS docs, or prior art:** Start with Exa web search (`exa_*` search tools) using focused queries, then read candidate pages with Exa fetch/crawl tools or `webfetch`.
- **Dynamic or JavaScript-rendered pages that return empty shells to static fetchers:** Use `playwright` (when exposed) to render and inspect the page text.
- **Authoritative local documentation for CLI, OS, or installed tool questions:** When the question specifically concerns locally installed Linux/Unix tools or system interfaces, supplement external docs with local `man`, `--help`, or installed version output—and label it clearly as local environment evidence rather than upstream documentation.
- **Built-in fallback (`websearch` / `webfetch`):** Use built-in web tools whenever Exa is absent, fails, returns zero relevant hits, or misses a critical primary source (for example, a specific vendor changelog, RFC, or issue tracker thread).

## Query Decomposition And Iteration

Good research separates broad orientation from targeted verification:

1. **Decompose multi-part questions before searching.** A single bloated query ("how does X compare to Y for Z with A and B in 2026") returns shallow listicles. Split it into atomic lookups: e.g., official spec for X's behavior on Z, release notes for version changes, and documented failure modes or limits.
2. **Search neutrally to avoid confirmation bias.** Do not embed your assumed answer in the query.
   - **Biased:** `"why tool X is faster than tool Y"`
   - **Neutral:** `"tool X vs tool Y throughput benchmark methodology"` and `"tool X known bottlenecks limitations"`
3. **Follow primary citations upstream.** When a blog post, forum answer, or summary quotes a spec, RFC, changelog, or benchmark, locate and inspect the upstream primary document rather than citing the summary.
4. **Pivot deliberately when a query stalls.** If two queries return only SEO recaps or stale posts, change strategy: search official domains/docs, look for exact symbol/flag/RFC/CVE identifiers, query changelogs/release tags, or switch to a complementary tool (`context7`, `deepwiki`, built-in `websearch`).
5. **Know when to stop.** Stop searching once every material sub-question has primary or corroborated support (or a documented search dead-end showing no authoritative public record exists). Do not keep collecting redundant secondary articles that repeat the same facts.

## Mandatory Page Inspection

Search result snippets and highlights are discovery leads, not evidence. They routinely omit version caveats, deprecation banners, negation, or benchmark conditions.

- Open and read the relevant section of every source you intend to cite.
- Record the exact heading, section, anchor, version tag, or passage location you inspected.
- If a promising URL cannot be fetched (paywall, blocked host, dead link, JS wall with no browser tool), do not cite its search snippet as verified fact. Note the inaccessible source and the resulting evidence gap in `sources.md` and `answer.md`.

## Honest Provenance Logging

Record every meaningful search attempt and inspected source in `sources.md`:

- **Search attempt:** Attempt ID (`A1`, `A2`, ...), tool name actually invoked, exact query or target library/repo, brief purpose, outcome, and visible result count (only if surfaced).
- **Used source:** Source ID (`S1`, `S2`, ...), title, URL (or local command/path if local doc), discovery tool, page-reading tool, inspected section/passage location, and publication date/author/version only when actually displayed.
- **Unavailable metadata:** Write `unavailable` whenever a tool does not surface a date, author, version, or provider detail. Never guess timestamps, infer an unknown search backend's name, or claim exhaustive coverage of the web.
