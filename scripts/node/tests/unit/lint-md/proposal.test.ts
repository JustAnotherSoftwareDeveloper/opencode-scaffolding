import { describe, expect, test } from "bun:test";
import { mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  PROPOSAL_RULE_IDS,
  lintProposalWorkspace,
  parseFrontmatter,
  validateProposalFrontmatter,
  validateProposalLinks,
  validateProposalSources,
  validateProposalStructure,
} from "../../../src/lib/lint-md/index.ts";

function withTempDir<T>(fn: (dir: string) => Promise<T> | T): Promise<T> {
  const dir = mkdtempSync(join(tmpdir(), "lint-md-proposal-"));
  return Promise.resolve(fn(dir)).finally(() => rmSync(dir, { recursive: true, force: true }));
}

const FIXTURES = join(import.meta.dir, "../../fixtures/proposal-workspaces");

describe("proposal frontmatter validation", () => {
  test("parses valid frontmatter and reports unclosed, non-mapping, and YAML errors", () => {
    expect(parseFrontmatter("# No fm")).toEqual({ data: null, line: 1, error: null });
    expect(parseFrontmatter("---\nunclosed").error).toContain("no closing delimiter");
    expect(parseFrontmatter("---\n- a\n---\n").error).toContain("must be a mapping");
    expect(parseFrontmatter("---\nkey: [broken\n---\n").error).not.toBeNull();
  });

  test("validates required fields, readiness values, and status", () => {
    const noFm = validateProposalFrontmatter("PROPOSAL.md", "# Plain");
    expect(noFm.frontmatter).toBeNull();
    expect(noFm.violations.map((v) => v.ruleId)).toEqual([
      PROPOSAL_RULE_IDS.MISSING_FRONTMATTER_FIELD,
    ]);

    const badYaml = validateProposalFrontmatter("PROPOSAL.md", "---\nkey: [broken\n---\n");
    expect(badYaml.violations.map((v) => v.ruleId)).toContain(PROPOSAL_RULE_IDS.INVALID_YAML);

    const badFields = validateProposalFrontmatter(
      "PROPOSAL.md",
      "---\ntitle: T\nreadiness: bogus\nstatus: '   '\n---\n",
    );
    const ids = badFields.violations.map((v) => v.ruleId);
    expect(ids).toContain(PROPOSAL_RULE_IDS.MISSING_FRONTMATTER_FIELD);
    expect(ids).toContain(PROPOSAL_RULE_IDS.INVALID_READINESS);
    expect(ids).toContain(PROPOSAL_RULE_IDS.MISSING_STATUS);
  });
});

describe("proposal structure, TOC, sources, and links", () => {
  test("detects duplicate H2s, out-of-order H2s, misplaced optional H2, TOC bugs, placeholders, comments, legacy artifacts", async () => {
    await withTempDir((dir) => {
      writeFileSync(join(dir, "01-requirements.md"), "# Old\n", "utf8");
      const content = [
        "---",
        "title: T",
        "---",
        "",
        "## Table of Contents",
        "",
        "- [Table of Contents](#table-of-contents)",
        "- [Sources](#sources)",
        "- [Sources](#sources)",
        "- [Ghost](#ghost)",
        "- [Recommendation](#recommendation)",
        "- [Technical Rationale](#technical-rationale)",
        "- [Questions](#questions)",
        "- [Options Considered](#options-considered)",
        "- [Implementation Details](#implementation-details)",
        "- [Verification Criteria](#verification-criteria)",
        "- [Stranded](#stranded)",
        "",
        "## Sources",
        "## Recommendation",
        "## Recommendation",
        "## Technical Rationale",
        "## Questions",
        "## Options Considered",
        "## Implementation Details",
        "## Verification Criteria",
        "## Stranded",
        "",
        "{{placeholder}}",
        "<!-- comment -->",
      ].join("\n");

      const ids = validateProposalStructure(dir, join(dir, "PROPOSAL.md"), content).map(
        (v) => v.ruleId,
      );
      expect(ids).toContain(PROPOSAL_RULE_IDS.DUPLICATE_HEADING);
      expect(ids).toContain(PROPOSAL_RULE_IDS.INVALID_H2_ORDER);
      expect(ids).toContain(PROPOSAL_RULE_IDS.TOC_DUPLICATE_ENTRY);
      expect(ids).toContain(PROPOSAL_RULE_IDS.TOC_SELF_LINK);
      expect(ids).toContain(PROPOSAL_RULE_IDS.TOC_STALE_ENTRY);
      expect(ids).toContain(PROPOSAL_RULE_IDS.UNRESOLVED_PLACEHOLDER);
      expect(ids).toContain(PROPOSAL_RULE_IDS.PUBLICATION_COMMENT);
      expect(ids).toContain(PROPOSAL_RULE_IDS.LEGACY_ARTIFACT);

      // Reversed TOC order when all H2s are in canonical order
      const wrongToc = [
        "## Table of Contents",
        "- [Sources](#sources)",
        "- [Recommendation](#recommendation)",
        "- [Technical Rationale](#technical-rationale)",
        "- [Questions](#questions)",
        "- [Options Considered](#options-considered)",
        "- [Implementation Details](#implementation-details)",
        "- [Verification Criteria](#verification-criteria)",
        "## Recommendation",
        "## Technical Rationale",
        "## Questions",
        "## Options Considered",
        "## Implementation Details",
        "## Verification Criteria",
        "## Sources",
      ].join("\n");
      const wrongTocIds = validateProposalStructure(dir, join(dir, "PROPOSAL.md"), wrongToc).map(
        (v) => v.ruleId,
      );
      expect(wrongTocIds).toContain(PROPOSAL_RULE_IDS.TOC_WRONG_ORDER);

      // Missing required H2 + missing TOC entry
      const minimalIds = validateProposalStructure(dir, join(dir, "PROPOSAL.md"), "## Sources").map(
        (v) => v.ruleId,
      );
      expect(minimalIds).toContain(PROPOSAL_RULE_IDS.TOC_MISSING_ENTRY);
    });
  });

  test("validates source manifests, symlinks, non-regular entries, duplicates, and relative links", async () => {
    await withTempDir((dir) => {
      const workspace = join(dir, "ws");
      mkdirSync(join(workspace, "subdir"), { recursive: true });
      const outside = join(dir, "outside.md");
      writeFileSync(outside, "# Outside\n", "utf8");
      const inside = join(workspace, "good.md");
      writeFileSync(inside, "# Good\n", "utf8");
      symlinkSync(outside, join(workspace, "escape-link.md"));
      symlinkSync(inside, join(workspace, "safe-link.md"));

      const proposalPath = join(workspace, "PROPOSAL.md");
      const content = [
        "## Sources",
        "- [Good](./good.md)",
        "- [Good again](./good.md)",
        "- [Extra](./extra.md)",
        "- [Escape](../outside.md)",
        "- [Anchor](#top)",
        "- [Web](https://example.com)",
      ].join("\n");

      const nonArray = validateProposalSources(workspace, proposalPath, content, {
        "source-documents": "not-array",
      });
      expect(nonArray.map((v) => v.ruleId)).toContain(PROPOSAL_RULE_IDS.MISSING_FRONTMATTER_FIELD);

      const emptyArr = validateProposalSources(workspace, proposalPath, "## No Sources", {
        "source-documents": [],
      });
      expect(emptyArr.map((v) => v.ruleId)).toContain(PROPOSAL_RULE_IDS.MISSING_FRONTMATTER_FIELD);

      const mixed = validateProposalSources(workspace, proposalPath, content, {
        "source-documents": [
          42,
          "../bad.md",
          "good.md",
          "good.md",
          "missing.md",
          "escape-link.md",
          "safe-link.md",
          "subdir",
        ],
      });
      const mixedIds = mixed.map((v) => v.ruleId);
      expect(mixedIds).toContain(PROPOSAL_RULE_IDS.SOURCE_DOC_UNSAFE_PATH);
      expect(mixedIds).toContain(PROPOSAL_RULE_IDS.SOURCE_DOC_DUPLICATE);
      expect(mixedIds).toContain(PROPOSAL_RULE_IDS.SOURCE_DOC_FILE_MISSING);
      expect(mixedIds).toContain(PROPOSAL_RULE_IDS.SOURCE_DOC_UNSAFE_SYMLINK);
      expect(mixedIds).toContain(PROPOSAL_RULE_IDS.SOURCE_DOC_NOT_REGULAR);
      expect(mixedIds).toContain(PROPOSAL_RULE_IDS.SOURCE_DOC_MISSING_IN_SOURCES);
      expect(mixedIds).toContain(PROPOSAL_RULE_IDS.SOURCE_INDEX_DUPLICATE);
      expect(mixedIds).toContain(PROPOSAL_RULE_IDS.SOURCE_INDEX_EXTRA);

      const linkIds = validateProposalLinks(workspace, proposalPath, content).map((v) => v.ruleId);
      expect(linkIds).toContain(PROPOSAL_RULE_IDS.RELATIVE_LINK_UNSAFE);
      expect(linkIds).toContain(PROPOSAL_RULE_IDS.RELATIVE_LINK_BROKEN);
    });
  });

  test("lintProposalWorkspace checks missing, symlink, directory, and valid fixture workspaces", async () => {
    await withTempDir(async (dir) => {
      const missing = await lintProposalWorkspace(dir);
      expect(missing.violations.map((v) => v.ruleId)).toEqual([PROPOSAL_RULE_IDS.MISSING_PROPOSAL]);

      const dirAsProposal = join(dir, "dir-ws");
      mkdirSync(join(dirAsProposal, "PROPOSAL.md"), { recursive: true });
      const nonFile = await lintProposalWorkspace(dirAsProposal);
      expect(nonFile.violations.map((v) => v.ruleId)).toEqual([PROPOSAL_RULE_IDS.MISSING_PROPOSAL]);

      const symWs = join(dir, "sym-ws");
      mkdirSync(symWs, { recursive: true });
      const target = join(dir, "real.md");
      writeFileSync(target, "# Real\n", "utf8");
      symlinkSync(target, join(symWs, "PROPOSAL.md"));
      const symRes = await lintProposalWorkspace(symWs);
      expect(symRes.violations.map((v) => v.ruleId)).toEqual([
        PROPOSAL_RULE_IDS.PROPOSAL_UNSAFE_SYMLINK,
      ]);
    });

    expect((await lintProposalWorkspace(join(FIXTURES, "valid-short"))).violations).toEqual([]);
    expect((await lintProposalWorkspace(join(FIXTURES, "valid-complex"))).violations).toEqual([]);
    expect(
      (await lintProposalWorkspace(join(FIXTURES, "invalid-frontmatter"))).violations.length,
    ).toBeGreaterThan(0);
  });
});
