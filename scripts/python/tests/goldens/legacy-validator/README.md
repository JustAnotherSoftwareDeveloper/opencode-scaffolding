# Frozen legacy-validator goldens

These fixtures pin the observable behavior of the legacy skill validators
before any projection switch or retirement. The golden test
(`tests/test_legacy_validator_goldens.py`) is test-only. It does not modify
source, entrypoints, or policy, and it does not regenerate goldens.

## Baseline sources

- Metadata package: `scripts/python/src/lib/skill_metadata/__init__.py`
- Metadata schema: `scripts/python/src/lib/skill_metadata/skill-selection.schema.json`
- Metadata CLI: `scripts/python/src/cli/validate_skill_meta.py` over
  `scripts/python/src/lib/validate_skill_meta/core.py`
- Shape CLI: `scripts/python/src/cli/validate_skill_md.py` over
  `scripts/python/src/lib/skill_validator/skill_md.py`
- Aggregate CLI: `scripts/python/src/cli/skill_validator.py` over
  `scripts/python/src/lib/skill_validator/registry.py`
- JavaScript validator: `scripts/validate-skills.js` (retired; goldens preserved)
- Collector helper: `scripts/python/src/lib/collect_skills/parser.py`,
  function `validate_skill_frontmatter` (retired; goldens preserved)

The aggregate and JavaScript validators are retired. Their captured goldens
remain as historical evidence and are asserted present, not executed. The
retained metadata and shape projections have switched to the canonical
projection modules, while the collector's retained `extract_frontmatter`
discovery path still reads frontmatter. The collector's duplicate
`validate_skill_frontmatter` metadata and description-prefix checks are retired;
its captured goldens remain historical evidence.

## Layout

- `meta/*/SKILL.md`: metadata CLI inputs.
- `shape/*/SKILL.md`: whole-file shape CLI inputs, also reused by the
  JavaScript validator because its file contract is equivalent.
- `aggregate/*/SKILL.md`: aggregate validator directories.
- `collector/*/SKILL.md`: collector-helper inputs.
- `<suite>/<case>.out`: exact captured stdout.
- `<suite>/<case>.exit`: expected process exit code.
- `collector/<case>.json`: captured error list rendered as indented JSON. This
  is preserved historical evidence for the retired
  `validate_skill_frontmatter` helper and is asserted present, not executed.

Metadata golden paths are relative to `scripts/python/`. JavaScript golden
arguments are the same fixtures relative to the repository root.

## Retained contract inventory

### Metadata CLI (`validate-skill-meta`)

| Case | Format | Files | Exit | Captured output |
| --- | --- | --- | --- | --- |
| `single-valid-json` | JSON | one valid | 0 | object `{valid: true, errors: []}` |
| `single-valid-text` | text | one valid | 0 | `VALID <path>` |
| `single-invalid-json` | JSON | one invalid | 1 | object with metadata error |
| `single-invalid-text` | text | one invalid | 1 | `INVALID <path>` plus errors |
| `multi-valid-json` | JSON | two valid | 0 | list of two objects |
| `multi-valid-text` | text | two valid | 0 | two `VALID` lines |
| `multi-invalid-json` | JSON | valid + invalid | 1 | list with one failure |
| `multi-invalid-text` | text | valid + invalid | 1 | `VALID`, `INVALID`, errors |
| `no-args` | default | none | 2 | Click missing-argument usage |

### Shape CLI (`validate-skill-md`)

| Case | Files | Exit | Captured output |
| --- | --- | --- | --- |
| `single-valid-json` | one valid | 0 | valid object |
| `single-invalid-json` | operation without numbered steps | 1 | body error |
| `multi-json` | valid + invalid body + name mismatch | 1 | list of three results |
| `no-args` | none | 2 | Click missing-argument usage |

### Aggregate CLI (`skill-validator`)

| Case | Exit | Captured output |
| --- | --- | --- |
| `valid-json` | 0 | all nine checks passed |
| `invalid-json` | 1 | `description-prefix` fails |

### JavaScript validator (`scripts/validate-skills.js`, retired)

| Case | Exit | Captured output |
| --- | --- | --- |
| `valid-json` | 0 | valid object |
| `invalid-json` | 1 | body error |
| `multi-json` | 1 | list of three results |
| `no-args` | 0 | empty result list `[]` |

These goldens preserve the retired script's behavior as historical evidence.
The script and its skill-architect schema mirror are absent, so the golden
test asserts these files exist and does not execute the removed validator.
The retained Python metadata and shape baselines still run.

### Collector helper (`validate_skill_frontmatter`, retired)

| Case | Captured behavior |
| --- | --- |
| `valid-skill` | no errors |
| `prefix-mismatch` | planning description-prefix error |
| `invalid-metadata` | unknown metadata field error |

These goldens are preserved historical evidence. The duplicate collector helper
is retired; the retained discovery path uses `extract_frontmatter` and the
canonical `normalize_skill_metadata`, whose description-prefix behavior differs
intentionally. The golden test asserts the files are present and checks the
replacement behavior.

## Running

From `scripts/python/`:

```bash
uv run --project . --directory . pytest \
  tests/test_legacy_validator_goldens.py --no-cov
```

The Python baselines run from `uv`; the retired JavaScript cases are now
preserved golden files, so no Node runtime is required. The unchanged full
package gate remains the separate command documented by the project.
