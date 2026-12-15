import { mkdirSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, isAbsolute, join, relative, resolve } from "node:path";

export function isInside(candidate: string, root: string): boolean {
  const rel = relative(resolve(root), resolve(candidate));
  return rel === "" || (!rel.startsWith("..") && !isAbsolute(rel));
}

export function containPath(root: string, candidate: string): string {
  const resolvedRoot = resolve(root);
  const resolvedTarget = resolve(resolvedRoot, candidate);
  if (!isInside(resolvedTarget, resolvedRoot)) {
    throw new Error(`Path escapes root ${resolvedRoot}: ${candidate}`);
  }
  return resolvedTarget;
}

export function atomicWriteText(destPath: string, content: string): void {
  const resolved = resolve(destPath);
  const parent = dirname(resolved);
  mkdirSync(parent, { recursive: true });
  const tmpPath = join(
    parent,
    `.${basename(resolved)}.${process.pid}.${Date.now()}.${Math.random().toString(16).slice(2)}.tmp`,
  );
  try {
    writeFileSync(tmpPath, content, "utf8");
    renameSync(tmpPath, resolved);
  } catch (err) {
    rmSync(tmpPath, { force: true });
    throw err;
  }
}
