import { describe, expect, test } from "bun:test";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

function withTempDir(fn: (dir: string) => void): void {
  const dir = mkdtempSync(join(tmpdir(), "lint-md-cli-int-"));
  try {
    fn(dir);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

function writeStream(dir: string, paths: string[]): string {
  const streamPath = join(dir, "selected-paths.bin");
  writeFileSync(streamPath, Buffer.from(paths.map((p) => `${p}\0`).join(""), "utf8"));
  return streamPath;
}

const cliPath = join(import.meta.dir, "../../src/cli/lint-md.ts");
const scriptsNodeDir = join(import.meta.dir, "../..");
const fixturesDir = join(import.meta.dir, "../fixtures/proposal-workspaces");
const displayTasksSkillPath = join(import.meta.dir, "../../../../skills/display-tasks/SKILL.md");

function runCli(...args: string[]) {
  return Bun.spawnSync(["bun", "run", cliPath, ...args], { env: { ...process.env } });
}

describe("lint-md CLI end-to-end", () => {
  test("--help prints usage to stdout and exits 0", () => {
    const result = runCli("--help");
    expect(result.exitCode).toBe(0);
    expect(result.stdout.toString("utf8")).toContain("lint-md");
    expect(result.stderr.toString("utf8")).toBe("");
  });

  test("clean generic file exits 0; violations exit 1; invalid inputs exit 3", () => {
    withTempDir((dir) => {
      const clean = join(dir, "clean.md");
      writeFileSync(clean, "# Heading\n\nParagraph.\n", "utf8");
      const ok = runCli("--", clean);
      expect(ok.exitCode).toBe(0);
      expect(ok.stderr.toString("utf8")).toBe("");

      const bad = join(dir, "bad.md");
      writeFileSync(bad, "# Dup\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n# Dup\n", "utf8");
      const viol = runCli("--", bad);
      expect(viol.exitCode).toBe(1);
      expect(viol.stderr.toString("utf8")).toContain("no-tables");
      expect(viol.stderr.toString("utf8")).toContain("no-duplicate-headings");

      const leadingDash = join(dir, "--flagged.md");
      writeFileSync(leadingDash, "# Title\n\nClean.\n", "utf8");
      const dashRun = Bun.spawnSync(["bun", "run", cliPath, "--", "--", "--flagged.md"], {
        cwd: dir,
        env: { ...process.env },
      });
      expect(dashRun.exitCode).toBe(0);
    });

    const missingArg = runCli();
    expect(missingArg.exitCode).toBe(3);
    expect(missingArg.stderr.toString("utf8")).toContain("no target file or directory specified");

    const notFound = runCli("--", "/nonexistent/path/file.md");
    expect(notFound.exitCode).toBe(3);
    expect(notFound.stderr.toString("utf8")).toContain("path not found");
  });

  test("proposal workspaces pass when valid and fail on structural violations", () => {
    expect(runCli("--", join(fixturesDir, "valid-short")).exitCode).toBe(0);
    expect(runCli("--", join(fixturesDir, "valid-complex")).exitCode).toBe(0);

    const missingH2 = runCli("--", join(fixturesDir, "missing-heading"));
    expect(missingH2.exitCode).toBe(1);
    expect(missingH2.stderr.toString("utf8")).toContain("proposal/invalid-h2-order");
  });

  test("skill path stream enforces TABLE-001/PLACE-001 and rejects malformed streams", () => {
    withTempDir((dir) => {
      const skillFile = join(dir, "SKILL.md");
      writeFileSync(skillFile, "# Dup\n\n| A | B |\n|---|---|\n\n# Dup\n", "utf8");
      const stream = writeStream(dir, [skillFile]);

      const res = Bun.spawnSync(["bun", "run", "lint:md", "--paths-from", stream], {
        cwd: scriptsNodeDir,
        env: { ...process.env },
      });
      expect(res.exitCode).toBe(1);
      const stderr = res.stderr.toString("utf8");
      expect(stderr).toContain("TABLE-001");
      expect(stderr).not.toContain("no-duplicate-headings");

      const malformed = join(dir, "bad.bin");
      writeFileSync(malformed, Buffer.from(`${skillFile}\0partial`, "utf8"));
      const badRes = runCli("--paths-from", malformed);
      expect(badRes.exitCode).toBe(3);
      expect(badRes.stderr.toString("utf8")).toContain("malformed");
    });
  });

  test("canonical display-tasks fenced table example passes ordinary lint", () => {
    expect(readFileSync(displayTasksSkillPath, "utf8")).toContain("```markdown");
    const res = runCli("--", displayTasksSkillPath);
    expect(res.exitCode).toBe(0);
  });
});
