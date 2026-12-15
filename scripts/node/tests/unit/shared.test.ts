import { afterEach, describe, expect, mock, spyOn, test } from "bun:test";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  ExitCode,
  atomicWriteText,
  containPath,
  die,
  formatError,
  isInside,
} from "../../src/lib/shared/index.ts";

function withTempDir(fn: (dir: string) => void): void {
  const dir = mkdtempSync(join(tmpdir(), "shared-unit-"));
  try {
    fn(dir);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

afterEach(() => {
  mock.restore();
});

describe("shared exit codes and errors", () => {
  test("exports generic exit code constants", () => {
    expect(ExitCode.OK).toBe(0);
    expect(ExitCode.RUNTIME_ERROR).toBe(1);
    expect(ExitCode.USAGE_ERROR).toBe(2);
    expect(ExitCode.ENVIRONMENT_ERROR).toBe(3);
  });

  test("formatError prefixes Error: once and appends newline", () => {
    expect(formatError("bad input")).toBe("Error: bad input\n");
    expect(formatError("Error: already prefixed")).toBe("Error: already prefixed\n");
  });

  test("die writes formatted error to stderr and exits", () => {
    const stderrSpy = spyOn(process.stderr, "write").mockImplementation(() => true);
    const exitSpy = spyOn(process, "exit").mockImplementation(() => {
      throw new Error("EXIT_SENTINEL");
    });

    expect(() => die("boom", ExitCode.USAGE_ERROR)).toThrow("EXIT_SENTINEL");
    expect(stderrSpy).toHaveBeenCalledWith("Error: boom\n");
    expect(exitSpy).toHaveBeenCalledWith(ExitCode.USAGE_ERROR);
  });
});

describe("shared path containment and atomic writes", () => {
  test("isInside and containPath allow contained paths and reject escapes", () => {
    withTempDir((dir) => {
      const root = join(dir, "repo");
      expect(isInside(root, root)).toBe(true);
      expect(isInside(join(root, "sub/a.md"), root)).toBe(true);
      expect(isInside(join(dir, "repo-other/a.md"), root)).toBe(false);
      expect(containPath(root, "sub/a.md")).toBe(join(root, "sub/a.md"));
      expect(() => containPath(root, "../outside.md")).toThrow("Path escapes root");
    });
  });

  test("atomicWriteText creates parents, writes content, and cleans temp on error", () => {
    withTempDir((dir) => {
      const dest = join(dir, "nested/output.txt");
      atomicWriteText(dest, "hello\n");
      expect(readFileSync(dest, "utf8")).toBe("hello\n");

      // Writing over a directory triggers rename failure and cleans up temp file
      const dirTarget = join(dir, "existing-dir");
      atomicWriteText(join(dirTarget, "child.txt"), "x");
      expect(() => atomicWriteText(dirTarget, "fail")).toThrow();

      // Clean write over existing regular file succeeds
      writeFileSync(dest, "old\n", "utf8");
      atomicWriteText(dest, "new\n");
      expect(readFileSync(dest, "utf8")).toBe("new\n");
    });
  });
});
