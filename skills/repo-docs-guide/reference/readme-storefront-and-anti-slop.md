# README Storefront And Anti-Slop Craft

Write `README.md` for a busy engineer evaluating or adopting the repository in under two
minutes. Prioritize instant orientation, verified runnable commands, and concrete limits
over exhaustive reference manuals.

## Storefront Anatomy

Order sections to match how a developer evaluates a repository: what it is, whether it
fits their problem, and how to run it. Omit sections that add no value for the project
type rather than leaving empty headers.

- **Title and 1–2 sentence pitch:** Name the project clearly (avoid "Welcome to...") and
  state what it does, who it is for, and the core problem it solves using concrete terms.
- **Optional badge bar (cap at ~3):** Include only high-signal status badges (for
  example, CI status, published package version, and license). Skip badges for private
  or unreleased repos without live endpoints.
- **Why this exists / capabilities and non-goals:** Summarize real capabilities tied to
  actual code behavior alongside explicit constraints, runtime/version floors, and
  non-goals so readers know immediately when *not* to use it.
- **Shortest working quickstart / install:** Show the single most common install or
  setup path (ideally 1–5 copy-pasteable lines). Move multi-environment, Docker, or
  source-build matrices to `INSTALL.md` or `SETUP.md` and link them.
- **Minimal runnable usage example:** Show real input and expected behavior in a
  language-tagged fenced code block (`sh`, `ts`, `py`, `go`, `json`) that works without
  hidden assumptions.
- **Repository map or architecture pointer (when non-trivial):** A compact 8–15 line
  directory tree or 1-paragraph overview linking to `ARCHITECTURE.md` or `docs/`.
- **Supplementary documentation links:** One-line descriptions linking to `SETUP.md`,
  `CONTRIBUTING.md`, `CHANGELOG.md`, `SECURITY.md`, or `docs/` when present.
- **License:** State the license explicitly by name and link directly to the root
  `LICENSE` file.

Keep rendered `README.md` well below GitHub's 500 KiB truncation ceiling; treat ~200
lines as the healthy landing-page target. Omit a manual Table of Contents on short
READMEs (GitHub renders an automatic outline dropdown); add one only when an unusually
long single-file README genuinely needs jump links.

## Anti-LLM-Slop Craft

AI-generated READMEs fail in predictable ways that erode developer trust and waste
coding-agent context tokens. Run these checks before committing:

- **Cut the hype lexicon:** Delete *blazing-fast, lightning-fast, seamless, effortless,
  cutting-edge, state-of-the-art, revolutionary, game-changer, enterprise-grade, robust,
  delve, tapestry, embark, leverage,* and *utilize*. Replace adjectives with concrete
  mechanisms or measured numbers.
- **Keep headings plain:** Avoid emoji-prefixed headings (`🚀 Features`, `⚡ Quick Start`,
  `🛠️ Architecture`) and decorative Unicode dividers.
- **Name constraints and trade-offs:** Every serious engineering tool has scope limits,
  supported OS/runtime floors, and trade-offs. State them directly instead of implying
  the project solves everything.
- **Verify every command and path:** Confirm every CLI flag, script name, environment
  variable, and relative file path exists in the current repository tree.
- **Eliminate orphaned artifacts:** Remove `[Insert description]`, `TODO`, placeholder
  badges, dead links, and boilerplate sections describing features not yet implemented.

### Before And After Examples

**Opening pitch (slop -> developer voice):**

- **Before:** "Welcome to NexusCore, a cutting-edge, blazing-fast framework engineered
  to revolutionize how developers leverage modern data pipelines with seamless
  performance."
- **After:** "NexusCore is a zero-dependency SQLite batch writer for Go 1.24+ that
  groups concurrent WAL-mode inserts into single transactions. Designed for single-node
  local persistence, not distributed multi-master replication."

**Capabilities list (slop -> concrete behavior):**

- **Before:** "🚀 Blazing-fast execution; 💡 Intuitive developer experience; 🔒
  Enterprise-grade security."
- **After:** "Concurrent WAL-mode batching with bounded memory queues; strict typed
  schema validation at startup; parameterized queries only with zero string
  interpolation."

## Portable GFM And Markdown Conventions

Use native GitHub Flavored Markdown features selectively so raw Markdown stays readable
in a terminal or editor (Google `docguide` plain-text principle):

- **Branch-aware relative links:** Link internal files and images with relative paths
  (`SETUP.md`, `docs/architecture.md`, or leading `/` from repository root) rather than
  hardcoded `https://github.com/.../blob/main/...` URLs so forks, tags, and branches
  stay unbroken.
- **Mermaid diagrams for system flows:** Use fenced ```` ```mermaid ```` blocks for
  compact architecture or sequence diagrams instead of stale binary screenshots. Avoid
  hardcoded custom colors in `%%{init}%%` blocks unless tested in both light and dark
  GitHub themes.
- **Restrained GFM alerts:** Reserve blockquote callouts (`> [!NOTE]`, `> [!TIP]`,
  `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]`) for genuine operational warnings or
  breaking caveats—never wrap routine paragraphs in alert boxes.
- **Theme-adaptive logos and banners:** When embedding light/dark-sensitive raster or
  SVG diagrams, use an HTML `<picture>` element with `prefers-color-scheme: dark` and
  `prefers-color-scheme: light` `<source>` tags plus a fallback `<img>` with clear
  `alt` text.
- **Respect repo-local Markdown linters:** Check for `.markdownlint*`, `Makefile`
  targets, or custom linters (such as OpenCode's `no-tables` rule) before using tables
  or extended syntax.

## Minimum Viable Documentation (MVD) Maintenance

- **Update docs in the same PR as code:** Treat stale commands, renamed flags, or
  changed defaults in `README.md` as defects in the change itself.
- **Link instead of duplicating:** Maintain each setup step or configuration contract in
  one canonical file and link to it from everywhere else.
- **Trim and delete dead docs:** A small set of accurate, maintained documents
  outperforms a sprawling library of unverified prose. Delete obsolete guides rather than
  leaving misleading instructions behind.
