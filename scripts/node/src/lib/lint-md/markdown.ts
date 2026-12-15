import { existsSync, readFileSync } from "node:fs";
import { isAbsolute, join } from "node:path";
import type { Heading, Root } from "mdast";
import { remark } from "remark";
import remarkGfm from "remark-gfm";
import remarkLint from "remark-lint";
import remarkLintNoDuplicateHeadings from "remark-lint-no-duplicate-headings";
import remarkLintNoHeadingPunctuation from "remark-lint-no-heading-punctuation";
import { lintProposalWorkspace } from "./proposal.ts";
import { noTablesPlugin } from "./rules.ts";
import { lintSkillDocument } from "./skill.ts";
import type { HeadingInfo, LintProfile, LintResult, MarkdownLink, Violation } from "./types.ts";

export function nodeText(node: unknown): string {
  if (!node || typeof node !== "object") return "";
  const record = node as { value?: unknown; children?: unknown[] };
  if (typeof record.value === "string") return record.value;
  return Array.isArray(record.children) ? record.children.map(nodeText).join("") : "";
}

export function extractHeadings(root: Root): HeadingInfo[] {
  return root.children
    .filter((child): child is Heading => child.type === "heading")
    .map((heading) => ({
      text: nodeText(heading).trim(),
      depth: heading.depth,
      line: heading.position?.start.line ?? 0,
    }));
}

export function headingToAnchor(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^\w\s-]/g, "")
    .replace(/\s+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "");
}

export function sectionText(
  content: string,
  heading: string,
): { text: string; line: number } | null {
  const lines = content.split("\n");
  const start = lines.findIndex((line) => line.trim() === `## ${heading}`);
  if (start === -1) return null;
  let end = lines.length;
  for (let i = start + 1; i < lines.length; i += 1) {
    if (/^##\s+/.test(lines[i])) {
      end = i;
      break;
    }
  }
  return { text: lines.slice(start + 1, end).join("\n"), line: start + 1 };
}

export function extractLinks(text: string, startLine = 1): MarkdownLink[] {
  const links: MarkdownLink[] = [];
  const pattern = /!?\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g;
  for (const [index, line] of text.split("\n").entries()) {
    pattern.lastIndex = 0;
    for (let match = pattern.exec(line); match; match = pattern.exec(line)) {
      links.push({ target: match[1], line: startLine + index });
    }
  }
  return links;
}

export function normalizeRelativePath(value: string): string | null {
  let decoded: string;
  try {
    decoded = decodeURIComponent(value.split("#", 1)[0].trim());
  } catch {
    return null;
  }
  if (!decoded || decoded.startsWith("#")) return null;
  if (/^[a-z][a-z0-9+.-]*:/i.test(decoded) || decoded.startsWith("//")) return null;
  const normalized = decoded.replace(/\\/g, "/").replace(/^\.\//, "");
  if (
    isAbsolute(normalized) ||
    /^[A-Za-z]:/.test(normalized) ||
    normalized.split("/").includes("..")
  ) {
    return "";
  }
  return normalized;
}

export function withoutFrontmatter(content: string): string {
  const lines = content.split("\n");
  if (lines[0]?.trim() !== "---") return content;
  const end = lines.findIndex((line, index) => index > 0 && line.trim() === "---");
  if (end === -1) return content;
  return lines.map((line, index) => (index <= end ? "" : line)).join("\n");
}

function buildPipeline() {
  return remark()
    .use(remarkGfm)
    .use(remarkLint)
    .use(noTablesPlugin)
    .use(remarkLintNoDuplicateHeadings)
    .use(remarkLintNoHeadingPunctuation);
}

export async function lintFile(
  filePath: string,
  profile: LintProfile = "generic",
): Promise<LintResult> {
  if (profile === "skill") return lintSkillDocument(filePath);

  const fileContent = readFileSync(filePath, "utf-8");
  const result = await buildPipeline().process(fileContent);
  const violations: Violation[] = result.messages.map((msg) => ({
    filePath,
    line: msg.line ?? null,
    column: msg.column ?? null,
    ruleId: typeof msg.ruleId === "string" ? msg.ruleId : "unknown",
    message: msg.message,
  }));
  return { violations, filePath };
}

export async function lintDirectory(dirPath: string): Promise<LintResult> {
  const workspaceResult = await lintProposalWorkspace(dirPath);
  const proposalPath = join(dirPath, "PROPOSAL.md");
  if (!existsSync(proposalPath)) return workspaceResult;
  const markdownResult = await lintFile(proposalPath, "proposal");
  return {
    filePath: proposalPath,
    violations: [...markdownResult.violations, ...workspaceResult.violations],
  };
}
