import { afterEach, describe, expect, mock, spyOn, test } from "bun:test";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { runLintMd } from "../../../src/cli/lint-md.ts";
import { LintExitCode } from "../../../src/lib/lint-md/index.ts";

afterEach(() => {
  mock.restore();
});

function withTempDir<T>(fn: (dir: string) => Promise<T> | T): Promise<T> {
  const dir = mkdtempSync(join(tmpdir(), "lint-md-cli-unit-"));
  return Promise.resolve(fn(dir)).finally(() => rmSync(dir, { recursive: true, force: true }));
}

function makeIo() {
  const err: string[] = [];
  return {
    err,
    io: {
      stderr: (text: string) => err.push(text),
    },
  };
}

describe("runLintMd unit adapter", () => {
  test("handles generic files, directories, skill streams, violations, and errors", async () => {
    await withTempDir(async (dir) => {
      const clean = join(dir, "clean.md");
      writeFileSync(clean, "# Clean\n\nParagraph.\n", "utf8");

      const ok = makeIo();
      expect(await runLintMd(["--", clean], ok.io)).toBe(LintExitCode.CLEAN);
      expect(ok.err.join("")).toBe("");

      const bad = join(dir, "bad.md");
      writeFileSync(bad, "# Dup\n\n# Dup\n", "utf8");
      const viol = makeIo();
      expect(await runLintMd([bad], viol.io)).toBe(LintExitCode.VIOLATIONS);
      expect(viol.err.join("")).toContain("no-duplicate-headings");

      const dirRun = makeIo();
      expect(
        await runLintMd(
          [join(import.meta.dir, "../../fixtures/proposal-workspaces/valid-short")],
          dirRun.io,
        ),
      ).toBe(LintExitCode.CLEAN);

      // Skill stream success & validation errors
      const stream = join(dir, "paths.bin");
      writeFileSync(stream, Buffer.from(`${clean}\0`, "utf8"));
      const streamOk = makeIo();
      expect(await runLintMd(["--paths-from", stream], streamOk.io)).toBe(LintExitCode.CLEAN);

      const streamCombo = makeIo();
      expect(await runLintMd(["--paths-from", stream, clean], streamCombo.io)).toBe(
        LintExitCode.INVALID_INPUT,
      );
      expect(streamCombo.err.join("")).toContain("cannot be combined");

      const streamWrongProfile = makeIo();
      expect(
        await runLintMd(["--paths-from", stream, "--profile", "generic"], streamWrongProfile.io),
      ).toBe(LintExitCode.INVALID_INPUT);
      expect(streamWrongProfile.err.join("")).toContain("requires the skill profile");

      // Missing target, unknown profile, skill without --paths-from, nonexistent path
      const missingTarget = makeIo();
      expect(await runLintMd([], missingTarget.io)).toBe(LintExitCode.INVALID_INPUT);

      const unknownProfile = makeIo();
      expect(await runLintMd(["--profile", "bogus", clean], unknownProfile.io)).toBe(
        LintExitCode.INVALID_INPUT,
      );

      const skillNoStream = makeIo();
      expect(await runLintMd(["--profile", "skill", clean], skillNoStream.io)).toBe(
        LintExitCode.INVALID_INPUT,
      );

      const missingFile = makeIo();
      expect(await runLintMd([join(dir, "absent.md")], missingFile.io)).toBe(
        LintExitCode.INVALID_INPUT,
      );

      // Unexpected processing error (stream pointing at missing target file) -> CONFIG_ERROR
      const brokenStream = join(dir, "broken-target.bin");
      writeFileSync(brokenStream, Buffer.from(`${join(dir, "nope.md")}\0`, "utf8"));
      const procErr = makeIo();
      expect(await runLintMd(["--paths-from", brokenStream], procErr.io)).toBe(
        LintExitCode.CONFIG_ERROR,
      );
      expect(procErr.err.join("")).toContain("lint processing failed");

      // Default io writes violations to process.stderr cleanly
      const stderrSpy = spyOn(process.stderr, "write").mockImplementation(() => true);
      expect(await runLintMd([bad])).toBe(LintExitCode.VIOLATIONS);
      expect(stderrSpy).toHaveBeenCalled();
    });
  });
});
