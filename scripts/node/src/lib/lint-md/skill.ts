import { existsSync, readFileSync } from "node:fs";
import { TextDecoder } from "node:util";
import type { Html, Root, Table, Text } from "mdast";
import { remark } from "remark";
import remarkGfm from "remark-gfm";
import { visit } from "unist-util-visit";
import { parse as parseYaml } from "yaml";
import {
  type LintResult,
  PathStreamError,
  SKILL_RULE_IDS,
  type Violation,
  createViolation,
} from "./types.ts";

const PLACEHOLDER_PATTERN = /<<[^<>\n]+>>/g;
const TAG_LIKE_HTML_PATTERN = /^<[^<>\n]+>$/;

function positionFromIndex(text: string, index: number): { line: number; column: number } {
  const before = text.slice(0, index);
  const lastNewline = before.lastIndexOf("\n");
  return {
    line: before.split("\n").length,
    column: index - lastNewline,
  };
}

function isYamlMapping(value: string): boolean {
  try {
    const parsed = parseYaml(value);
    return parsed !== null && typeof parsed === "object" && !Array.isArray(parsed);
  } catch {
    return false;
  }
}

export function maskFrontmatter(content: string): string {
  const lines = content.split("\n");
  if ((lines[0] ?? "").replace(/\r$/, "").trim() !== "---") return content;

  let end = -1;
  for (let index = 1; index < lines.length; index += 1) {
    const line = (lines[index] ?? "").replace(/\r$/, "").trim();
    if (line === "---" || line === "...") {
      end = index;
      break;
    }
  }
  if (end === -1) return content;
  if (!isYamlMapping(lines.slice(1, end).join("\n"))) return content;

  return lines.map((line, index) => (index <= end ? "" : line)).join("\n");
}

function addPlaceholder(
  violations: Violation[],
  filePath: string,
  masked: string,
  index: number,
): void {
  const pos = positionFromIndex(masked, index);
  violations.push(
    createViolation(
      filePath,
      SKILL_RULE_IDS.PLACEHOLDER,
      "Unresolved placeholder marker is not allowed",
      pos.line,
      pos.column,
    ),
  );
}

function lintPlaceholders(
  filePath: string,
  masked: string,
  tree: Root,
  violations: Violation[],
): void {
  visit(tree, "text", (node: Text) => {
    const start = node.position?.start?.offset;
    const end = node.position?.end?.offset;
    if (start == null || end == null) return;
    const source = masked.slice(start, end);
    for (const match of source.matchAll(PLACEHOLDER_PATTERN)) {
      addPlaceholder(violations, filePath, masked, start + (match.index ?? 0));
    }
  });

  visit(tree, "html", (node: Html) => {
    const start = node.position?.start?.offset;
    const end = node.position?.end?.offset;
    if (start == null || end == null) return;
    const value = node.value.trim();
    if (value.startsWith("<!--") || !TAG_LIKE_HTML_PATTERN.test(value)) return;
    if (masked[start - 1] !== "<" || masked[end] !== ">") return;
    addPlaceholder(violations, filePath, masked, start - 1);
  });
}

export function lintSkillContent(filePath: string, content: string): Violation[] {
  const masked = maskFrontmatter(content);
  const tree = remark().use(remarkGfm).parse(masked) as Root;
  const violations: Violation[] = [];

  visit(tree, "table", (node: Table) => {
    const start = node.position?.start;
    violations.push(
      createViolation(
        filePath,
        SKILL_RULE_IDS.TABLE,
        "Tables are not allowed",
        start?.line ?? null,
        start?.column ?? null,
      ),
    );
  });

  lintPlaceholders(filePath, masked, tree, violations);
  return violations;
}

export async function lintSkillDocument(filePath: string): Promise<LintResult> {
  const content = readFileSync(filePath, "utf-8");
  return { violations: lintSkillContent(filePath, content), filePath };
}

export function decodeSelectedPaths(stream: Buffer): string[] {
  if (stream.length === 0) {
    throw new PathStreamError("selected path stream is empty");
  }
  if (stream[stream.length - 1] !== 0) {
    throw new PathStreamError(
      "selected path stream is malformed: the final entry is not NUL-terminated",
    );
  }

  let text: string;
  try {
    text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(stream);
  } catch {
    throw new PathStreamError("selected path stream is malformed: invalid UTF-8");
  }

  const entries = text.split("\0");
  entries.pop();
  if (entries.some((entry) => entry.length === 0)) {
    throw new PathStreamError("selected path stream is malformed: an entry is empty");
  }
  return entries;
}

export function readSelectedPaths(streamPath: string): string[] {
  if (!existsSync(streamPath)) {
    throw new PathStreamError(`selected path stream does not exist: ${streamPath}`);
  }
  return decodeSelectedPaths(readFileSync(streamPath));
}

export async function lintSkillPathStream(streamPath: string): Promise<LintResult[]> {
  const paths = readSelectedPaths(streamPath);
  const results: LintResult[] = [];
  for (const path of paths) {
    results.push(await lintSkillDocument(path));
  }
  return results;
}
