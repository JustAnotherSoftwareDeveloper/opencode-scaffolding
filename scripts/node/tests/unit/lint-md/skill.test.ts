import { describe, expect, test } from "bun:test";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  PathStreamError,
  decodeSelectedPaths,
  lintSkillContent,
  lintSkillDocument,
  lintSkillPathStream,
  maskFrontmatter,
  readSelectedPaths,
} from "../../../src/lib/lint-md/index.ts";

function withTempDir<T>(fn: (dir: string) => Promise<T> | T): Promise<T> {
  const dir = mkdtempSync(join(tmpdir(), "lint-md-skill-"));
  return Promise.resolve(fn(dir)).finally(() => rmSync(dir, { recursive: true, force: true }));
}

describe("maskFrontmatter and skill profile linting", () => {
  test("masks valid YAML mapping frontmatter and leaves non-mappings intact", () => {
    expect(maskFrontmatter("# Body\n")).toBe("# Body\n");
    expect(maskFrontmatter("---\nunclosed\n")).toBe("---\nunclosed\n");
    expect(maskFrontmatter("---\n- list\n---\n# Body\n")).toBe("---\n- list\n---\n# Body\n");
    expect(maskFrontmatter("---\nname: [broken\n---\n# Body\n")).toBe(
      "---\nname: [broken\n---\n# Body\n",
    );
    expect(maskFrontmatter("---\nname: demo\n...\n# Body\n")).toBe("\n\n\n# Body\n");
  });

  test("reports TABLE-001 and PLACE-001 (text and split HTML) while ignoring comments/code", () => {
    const content = [
      "---",
      "name: demo",
      "description: <<ignored-in-frontmatter>>",
      "---",
      "",
      "# Title",
      "",
      "<!-- <<ignored-comment>> -->",
      "<div class='x'>ok</div>",
      "<span>ok</span>",
      "`<<ignored-inline-code>>`",
      "",
      "Live text <<123>> and HTML <<tag>> placeholder.",
      "",
      "| A | B |",
      "|---|---|",
      "| 1 | 2 |",
      "",
    ].join("\n");

    const violations = lintSkillContent("SKILL.md", content);
    expect(violations.map((v) => v.ruleId)).toEqual(["TABLE-001", "PLACE-001", "PLACE-001"]);
  });

  test("handles NUL-terminated path streams and fails closed on malformed streams", async () => {
    expect(() => decodeSelectedPaths(Buffer.alloc(0))).toThrow(PathStreamError);
    expect(() => decodeSelectedPaths(Buffer.from("no-nul", "utf8"))).toThrow("not NUL-terminated");
    expect(() => decodeSelectedPaths(Buffer.from([0xff, 0]))).toThrow("invalid UTF-8");
    expect(() => decodeSelectedPaths(Buffer.from("\0", "utf8"))).toThrow("an entry is empty");
    expect(() => decodeSelectedPaths(Buffer.from("a.md\0\0", "utf8"))).toThrow("an entry is empty");
    expect(decodeSelectedPaths(Buffer.from("a.md\0b.md\0", "utf8"))).toEqual(["a.md", "b.md"]);

    await withTempDir(async (dir) => {
      expect(() => readSelectedPaths(join(dir, "missing.bin"))).toThrow("does not exist");

      const doc = join(dir, "SKILL.md");
      writeFileSync(doc, "# Clean\n\nNo tables.\n", "utf8");
      const stream = join(dir, "paths.bin");
      writeFileSync(stream, Buffer.from(`${doc}\0`, "utf8"));

      expect((await lintSkillDocument(doc)).violations).toEqual([]);
      const results = await lintSkillPathStream(stream);
      expect(results).toHaveLength(1);
      expect(results[0]?.violations).toEqual([]);
    });
  });
});
