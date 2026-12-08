import { existsSync, readFileSync } from "node:fs";
import { TextDecoder } from "node:util";
import type { Html, Root, Table, Text } from "mdast";
import { remark } from "remark";
import remarkGfm from "remark-gfm";
import { visit } from "unist-util-visit";
import { parse as parseYaml } from "yaml";
import type { LintResult, Violation } from "./core.ts";

/**
 * The skill profile owns exactly these authoring rules.
 *
 * Python owns scope, metadata, body, role, closure, and route evidence; the
 * selected-path stream carries only the documents Bun should syntax-check.
 * The generic and proposal profiles keep their existing rule sets.
 */
export const SKILL_RULE_IDS = {
  PLACEHOLDER: "PLACE-001",
  TABLE: "TABLE-001",
} as const;

export class PathStreamError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "PathStreamError";
  }
}

const PLACEHOLDER_PATTERN = /<<[^<>\n]+>>/g;
const TAG_LIKE_HTML_PATTERN = /^<[^<>\n]+>$/;

interface SourcePosition {
  line: number;
  column: number;
}

function positionFromIndex(text: string, index: number): SourcePosition {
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

/**
 * Mask a closed YAML frontmatter block while preserving line count.
 *
 * Only a `---` first line opens frontmatter, and the candidate must parse as a
 * YAML mapping. A document that starts with an ordinary thematic break and
 * later contains a setext heading therefore keeps its body unmasked. Masked
 * lines become empty strings, which keeps body lines at their original line
 * and column so diagnostics stay accurate.
 */
function maskFrontmatter(content: string): string {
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
  const position = positionFromIndex(masked, index);
  violations.push({
    filePath,
    line: position.line,
    column: position.column,
    ruleId: SKILL_RULE_IDS.PLACEHOLDER,
    message: "Unresolved placeholder marker is not allowed",
  });
}

/**
 * Report PLACE-001 only for source text that is live prose.
 *
 * Markdown sometimes splits `<<name>>` into text plus an inline HTML node for
 * `<name>`. Text nodes are scanned directly, and a tag-like HTML node counts
 * only when the surrounding characters complete the same `<<...>>` marker.
 * HTML attributes and blocks, comments (closed or running to end of file),
 * link destinations, reference definitions, code, and inline code are not
 * text nodes and therefore do not trigger the rule.
 */
function lintPlaceholders(
  filePath: string,
  masked: string,
  tree: Root,
  violations: Violation[],
): void {
  visit(tree, "text", (node: Text) => {
    const start = node.position?.start;
    const end = node.position?.end;
    if (!start || !end || start.offset == null || end.offset == null) return;

    const source = masked.slice(start.offset, end.offset);
    for (const match of source.matchAll(PLACEHOLDER_PATTERN)) {
      if (match.index == null) continue;
      addPlaceholder(violations, filePath, masked, start.offset + match.index);
    }
  });

  visit(tree, "html", (node: Html) => {
    const start = node.position?.start;
    const end = node.position?.end;
    if (!start || !end || start.offset == null || end.offset == null) return;

    const value = node.value.trim();
    if (value.startsWith("<!--")) return;
    if (!TAG_LIKE_HTML_PATTERN.test(value)) return;
    if (masked[start.offset - 1] !== "<" || masked[end.offset] !== ">") return;

    addPlaceholder(violations, filePath, masked, start.offset - 1);
  });
}

function lintContent(filePath: string, content: string): Violation[] {
  const masked = maskFrontmatter(content);
  const tree = remark().use(remarkGfm).parse(masked) as Root;
  const violations: Violation[] = [];

  visit(tree, "table", (node: Table) => {
    const start = node.position?.start;
    violations.push({
      filePath,
      line: start?.line ?? null,
      column: start?.column ?? null,
      ruleId: SKILL_RULE_IDS.TABLE,
      message: "Tables are not allowed",
    });
  });

  lintPlaceholders(filePath, masked, tree, violations);
  return violations;
}

/**
 * Lint one selected skill document with the skill profile.
 *
 * Every path the producer selected is consumed. Scope exclusion is
 * Python-owned: an excluded document is absent from the stream rather than
 * dropped again here. The function owns only PLACE-001 and TABLE-001 and
 * never runs the generic or proposal pipelines.
 */
export async function lintSkillDocument(filePath: string): Promise<LintResult> {
  const content = readFileSync(filePath, "utf-8");
  return { violations: lintContent(filePath, content), filePath };
}

/**
 * Decode a complete NUL-terminated selected-path stream.
 *
 * Every entry, including the last, must be followed by a NUL byte. UTF-8 is
 * decoded strictly, so malformed bytes fail instead of producing a different
 * path spelling. The whole stream is validated here before any document is
 * read, so a partial or malformed nonempty stream is rejected before lint.
 */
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
  if (entries.length === 0) {
    throw new PathStreamError("selected path stream is malformed: no entries");
  }
  if (entries.some((entry) => entry.length === 0)) {
    throw new PathStreamError("selected path stream is malformed: an entry is empty");
  }
  return entries;
}

/**
 * Read and decode a selected-path stream file.
 */
export function readSelectedPaths(streamPath: string): string[] {
  if (!existsSync(streamPath)) {
    throw new PathStreamError(`selected path stream does not exist: ${streamPath}`);
  }
  return decodeSelectedPaths(readFileSync(streamPath));
}

/**
 * Lint every path in a malformed-stream-rejecting NUL list.
 *
 * The stream is decoded completely before the first document is opened.
 */
export async function lintSkillPathStream(streamPath: string): Promise<LintResult[]> {
  const paths = readSelectedPaths(streamPath);
  const results: LintResult[] = [];
  for (const path of paths) {
    results.push(await lintSkillDocument(path));
  }
  return results;
}
