export type LintProfile = "generic" | "proposal" | "skill";

export const LintExitCode = {
  CLEAN: 0,
  VIOLATIONS: 1,
  CONFIG_ERROR: 2,
  INVALID_INPUT: 3,
} as const;

export type LintExitCodeValue = (typeof LintExitCode)[keyof typeof LintExitCode];

export interface Violation {
  filePath: string;
  line: number | null;
  column: number | null;
  ruleId: string;
  message: string;
}

export interface LintResult {
  violations: Violation[];
  filePath: string;
}

export interface HeadingInfo {
  text: string;
  depth: number;
  line: number;
}

export interface MarkdownLink {
  target: string;
  line: number;
}

export const SKILL_RULE_IDS = {
  PLACEHOLDER: "PLACE-001",
  TABLE: "TABLE-001",
} as const;

export const PROPOSAL_RULE_IDS = {
  MISSING_PROPOSAL: "proposal/missing-proposal",
  PROPOSAL_UNSAFE_SYMLINK: "proposal/proposal-unsafe-symlink",
  INVALID_YAML: "proposal/invalid-yaml",
  MISSING_FRONTMATTER_FIELD: "proposal/missing-frontmatter-field",
  INVALID_READINESS: "proposal/invalid-readiness",
  MISSING_STATUS: "proposal/missing-status",
  INVALID_H2_ORDER: "proposal/invalid-h2-order",
  DUPLICATE_HEADING: "proposal/duplicate-heading",
  TOC_MISSING_ENTRY: "proposal/toc-missing-entry",
  TOC_STALE_ENTRY: "proposal/toc-stale-entry",
  TOC_SELF_LINK: "proposal/toc-self-link",
  TOC_WRONG_ORDER: "proposal/toc-wrong-order",
  TOC_DUPLICATE_ENTRY: "proposal/toc-duplicate-entry",
  SOURCE_DOC_UNSAFE_PATH: "proposal/source-document-unsafe-path",
  SOURCE_DOC_MISSING_IN_SOURCES: "proposal/source-document-missing-in-sources",
  SOURCE_DOC_FILE_MISSING: "proposal/source-document-file-missing",
  SOURCE_DOC_NOT_REGULAR: "proposal/source-document-not-regular",
  SOURCE_DOC_UNSAFE_SYMLINK: "proposal/source-document-unsafe-symlink",
  SOURCE_DOC_DUPLICATE: "proposal/source-document-duplicate",
  SOURCE_INDEX_EXTRA: "proposal/source-index-extra",
  SOURCE_INDEX_DUPLICATE: "proposal/source-index-duplicate",
  RELATIVE_LINK_BROKEN: "proposal/relative-link-broken",
  RELATIVE_LINK_UNSAFE: "proposal/relative-link-unsafe",
  UNRESOLVED_PLACEHOLDER: "proposal/unresolved-placeholder",
  PUBLICATION_COMMENT: "proposal/publication-comment",
  LEGACY_ARTIFACT: "proposal/legacy-artifact",
} as const;

export class PathStreamError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "PathStreamError";
  }
}

export function createViolation(
  filePath: string,
  ruleId: string,
  message: string,
  line: number | null = null,
  column: number | null = null,
): Violation {
  return { filePath, line, column, ruleId, message };
}
