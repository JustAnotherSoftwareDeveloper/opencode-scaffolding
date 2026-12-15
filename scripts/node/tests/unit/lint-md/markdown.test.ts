import { describe, expect, test } from "bun:test";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Root } from "mdast";
import { remark } from "remark";
import {
  extractHeadings,
  extractLinks,
  formatResults,
  formatViolation,
  headingToAnchor,
  lintDirectory,
  lintFile,
  nodeText,
  normalizeRelativePath,
  sectionText,
  withoutFrontmatter,
} from "../../../src/lib/lint-md/index.ts";

function withTempDir<T>(fn: (dir: string) => Promise<T> | T): Promise<T> {
  const dir = mkdtempSync(join(tmpdir(), "lint-md-markdown-"));
  return Promise.resolve(fn(dir)).finally(() => rmSync(dir, { recursive: true, force: true }));
}

describe("formatViolation and formatResults", () => {
  test("formats line/column locations and flattens results", () => {
    expect(formatViolation("a.md", 10, 3, "no-tables", "bad")).toBe("a.md:10:3  no-tables  bad");
    expect(formatViolation("a.md", 10, null, "no-tables", "bad")).toBe("a.md:10  no-tables  bad");
    expect(formatViolation("a.md", null, null, "no-tables", "bad")).toBe("a.md  no-tables  bad");
    expect(
      formatResults([
        {
          filePath: "a.md",
          violations: [{ filePath: "a.md", line: 1, column: 2, ruleId: "r", message: "m" }],
        },
      ]),
    ).toBe("a.md:1:2  r  m");
  });
});

describe("markdown parsing helpers", () => {
  test("nodeText, extractHeadings, headingToAnchor, sectionText, extractLinks", () => {
    expect(nodeText(null)).toBe("");
    expect(nodeText({})).toBe("");
    expect(nodeText({ value: "hi" })).toBe("hi");

    const tree = remark().parse("# Hello **World**!\n\n## Sub\n") as Root;
    const headings = extractHeadings(tree);
    expect(headings.map((h) => h.text)).toEqual(["Hello World!", "Sub"]);
    expect(headingToAnchor("Hello, World! -- Test")).toBe("hello-world-test");

    const doc = "## First\nline 1\n## Second\nline 2\n";
    expect(sectionText(doc, "First")).toEqual({ text: "line 1", line: 1 });
    expect(sectionText(doc, "Second")).toEqual({ text: "line 2\n", line: 3 });
    expect(sectionText(doc, "Missing")).toBeNull();

    expect(extractLinks('[A](a.md "title") ![B](./b.png)\n[C](#c)', 5)).toEqual([
      { target: "a.md", line: 5 },
      { target: "./b.png", line: 5 },
      { target: "#c", line: 6 },
    ]);
  });

  test("normalizeRelativePath and withoutFrontmatter handle edge forms", () => {
    expect(normalizeRelativePath("%E0%A4%A")).toBeNull();
    expect(normalizeRelativePath("#anchor")).toBeNull();
    expect(normalizeRelativePath("https://example.com")).toBeNull();
    expect(normalizeRelativePath("//cdn.example.com/a")).toBeNull();
    expect(normalizeRelativePath("../escape.md")).toBe("");
    expect(normalizeRelativePath("/abs/path.md")).toBe("");
    expect(normalizeRelativePath("./dir/file.md#sec")).toBe("dir/file.md");

    expect(withoutFrontmatter("# Plain")).toBe("# Plain");
    expect(withoutFrontmatter("---\nunclosed")).toBe("---\nunclosed");
    expect(withoutFrontmatter("---\ntitle: A\n---\n# Body")).toBe("\n\n\n# Body");
  });
});

describe("lintFile and lintDirectory", () => {
  test("lints clean generic, generic violations, skill profile, and proposal dirs", async () => {
    await withTempDir(async (dir) => {
      const clean = join(dir, "clean.md");
      writeFileSync(clean, "# Heading\n\nBody.\n", "utf8");
      expect((await lintFile(clean)).violations).toEqual([]);

      const bad = join(dir, "bad.md");
      writeFileSync(bad, "# Dup!\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n# Dup!\n", "utf8");
      const ids = (await lintFile(bad)).violations.map((v) => v.ruleId);
      expect(ids).toContain("no-tables");
      expect(ids).toContain("no-duplicate-headings");
      expect(ids).toContain("no-heading-punctuation");

      const skillDoc = join(dir, "SKILL.md");
      writeFileSync(skillDoc, "# Title\n\nA <<slot>>.\n", "utf8");
      const skillRes = await lintFile(skillDoc, "skill");
      expect(skillRes.violations.map((v) => v.ruleId)).toEqual(["PLACE-001"]);

      const emptyDir = join(dir, "empty-proposal");
      writeFileSync(join(dir, "dummy"), "x");
      const missingRes = await lintDirectory(emptyDir);
      expect(missingRes.violations.map((v) => v.ruleId)).toEqual(["proposal/missing-proposal"]);
    });

    const fixtures = join(import.meta.dir, "../../fixtures/proposal-workspaces");
    expect((await lintDirectory(join(fixtures, "valid-short"))).violations).toEqual([]);
  });
});
