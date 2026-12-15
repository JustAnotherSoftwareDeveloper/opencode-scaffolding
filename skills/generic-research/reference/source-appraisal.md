# Source Appraisal

Evaluate every source relative to the specific claim, target domain, and version or time boundary. Quality is contextual: a GitHub issue comment can be decisive evidence for an undocumented bug while being weak evidence for an official stability guarantee.

## Appraisal Dimensions

Check the dimensions that materially affect the claim rather than scoring every source mechanically:

- **Primary vs. secondary distance:** Prefer the source closest to the phenomenon—official specs, RFCs, man pages, source code, release notes, official vendor docs, peer-reviewed or reproducible empirical studies—over third-party blogs, Q&A summaries, or AI-repackaged tutorials. When citing a secondary synthesis, verify whether it accurately reflects the primary source.
- **Scope and version applicability:** Confirm the source matches the exact software version, OS/kernel/distro, hardware, protocol revision, jurisdiction, or workload in question. A 2022 guide or v1 doc can be flatly wrong for v3 even on an official domain.
- **Freshness vs. stability:** Distinguish fast-moving topics (cloud APIs, active OSS tools, security advisories, pricing) from slow-moving ones (POSIX semantics, TCP mechanics, cryptographic primitives). Remember that a page's publication or "last updated" date does not prove every section on the page is current—check release versions, deprecation banners, and changelogs.
- **Independence and circular citations:** Count independent lines of evidence, not URLs. Five blog posts paraphrasing the same release note or Stack Overflow answer equal **one** source, not five-way corroboration. Trace claims back to their common origin.
- **Method visibility and reproducibility:** For benchmarks, comparisons, or empirical claims, inspect whether the workload, environment, configuration, sample size, and failure cases are disclosed. Unreproducible headline numbers without methodology are weak evidence.
- **Incentives and blind spots:** Vendor docs and marketing pages highlight happy paths and omit sharp edges, migration costs, or lock-in. Issue trackers and incident postmortems over-represent edge-case failures. Balance both perspectives when the question covers real-world behavior.

## Common Source Traps

Watch for these recurring LLM research mistakes:

- **Snippet quoting:** Citing a truncated search highlight without reading the surrounding caveats (e.g., missing "deprecated in 2.4" or "only applies on Linux").
- **Authority-by-prestige:** Assuming a famous blog or top search result is accurate without checking the actual spec or release notes.
- **Silent conflict resolution:** Averaging two contradictory sources or quietly picking the most confident-sounding one instead of inspecting why they differ (often version skew, OS differences, or different configurations).
- **Undated evergreen claims:** Treating an undated wiki/tutorial page as current behavior without cross-checking a dated changelog, commit, or versioned doc.

## Handling Conflicting Or Incomplete Evidence

When authoritative sources disagree:

1. Check whether the disagreement is **apparent** (different versions, platforms, flags, or definitions) or **genuine** (unresolved ambiguity, disputed measurement, or undocumented behavior).
2. Report both sides with their exact source IDs, contexts, and dates/versions.
3. State clearly what remains unverified and what single observation or test would settle it (without inventing a verdict).
