import { existsSync, lstatSync, realpathSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { isInside } from "../shared/index.ts";
import { extractLinks, normalizeRelativePath, sectionText } from "./markdown.ts";
import { type MarkdownLink, PROPOSAL_RULE_IDS, type Violation, createViolation } from "./types.ts";

function validateSourceFile(
  workspace: string,
  source: string,
  filePath: string,
  line: number,
): Violation[] {
  const target = resolve(workspace, source);
  if (!existsSync(target)) {
    return [
      createViolation(
        filePath,
        PROPOSAL_RULE_IDS.SOURCE_DOC_FILE_MISSING,
        `source-documents entry "${source}" does not resolve to an existing file`,
        line,
      ),
    ];
  }
  if (lstatSync(target).isSymbolicLink()) {
    const real = realpathSync(target);
    if (!isInside(real, workspace)) {
      return [
        createViolation(
          filePath,
          PROPOSAL_RULE_IDS.SOURCE_DOC_UNSAFE_SYMLINK,
          `source-documents entry "${source}" resolves outside the workspace`,
          line,
        ),
      ];
    }
  }
  if (!statSync(target).isFile()) {
    return [
      createViolation(
        filePath,
        PROPOSAL_RULE_IDS.SOURCE_DOC_NOT_REGULAR,
        `source-documents entry "${source}" is not a regular file`,
        line,
      ),
    ];
  }
  return [];
}

export function validateProposalSources(
  workspace: string,
  proposalPath: string,
  content: string,
  frontmatter: Record<string, unknown> | null,
): Violation[] {
  const violations: Violation[] = [];
  const sourceSection = sectionText(content, "Sources");
  const indexedSources = sourceSection
    ? extractLinks(sourceSection.text, sourceSection.line + 1)
        .map((link) => ({ ...link, normalized: normalizeRelativePath(link.target) }))
        .filter((link): link is MarkdownLink & { normalized: string } => Boolean(link.normalized))
    : [];
  const indexedCounts = new Map<string, number>();
  for (const source of indexedSources) {
    indexedCounts.set(source.normalized, (indexedCounts.get(source.normalized) ?? 0) + 1);
  }

  const declaredSources = frontmatter?.["source-documents"];
  const declared = new Set<string>();
  if (!Array.isArray(declaredSources)) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.MISSING_FRONTMATTER_FIELD,
        "source-documents must be an array of safe relative paths",
        1,
      ),
    );
  } else {
    if (declaredSources.length === 0) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.MISSING_FRONTMATTER_FIELD,
          "source-documents must contain at least one copied source path",
          1,
        ),
      );
    }
    for (const [index, value] of declaredSources.entries()) {
      if (typeof value !== "string") {
        violations.push(
          createViolation(
            proposalPath,
            PROPOSAL_RULE_IDS.SOURCE_DOC_UNSAFE_PATH,
            `source-documents entry at index ${index} is not a string`,
            1,
          ),
        );
        continue;
      }
      const normalized = normalizeRelativePath(value);
      if (!normalized) {
        violations.push(
          createViolation(
            proposalPath,
            PROPOSAL_RULE_IDS.SOURCE_DOC_UNSAFE_PATH,
            `source-documents entry "${value}" is not a safe relative path`,
            1,
          ),
        );
        continue;
      }
      if (declared.has(normalized)) {
        violations.push(
          createViolation(
            proposalPath,
            PROPOSAL_RULE_IDS.SOURCE_DOC_DUPLICATE,
            `source-documents entry "${normalized}" is duplicated`,
            1,
          ),
        );
      }
      declared.add(normalized);
      violations.push(...validateSourceFile(workspace, normalized, proposalPath, 1));
      if (!indexedCounts.has(normalized)) {
        violations.push(
          createViolation(
            proposalPath,
            PROPOSAL_RULE_IDS.SOURCE_DOC_MISSING_IN_SOURCES,
            `source-documents entry "${normalized}" is missing from Sources`,
            sourceSection?.line ?? null,
          ),
        );
      }
    }
  }

  for (const [source, count] of indexedCounts) {
    if (count > 1) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.SOURCE_INDEX_DUPLICATE,
          `Sources contains duplicate internal entry "${source}"`,
          sourceSection?.line ?? null,
        ),
      );
    }
    if (!declared.has(source)) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.SOURCE_INDEX_EXTRA,
          `Sources contains undeclared internal entry "${source}"`,
          sourceSection?.line ?? null,
        ),
      );
    }
  }
  return violations;
}

export function validateProposalLinks(
  workspace: string,
  proposalPath: string,
  content: string,
): Violation[] {
  const violations: Violation[] = [];
  for (const link of extractLinks(content)) {
    if (link.target.startsWith("#")) continue;
    const normalized = normalizeRelativePath(link.target);
    if (normalized === null) continue;
    if (normalized === "") {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.RELATIVE_LINK_UNSAFE,
          `Relative link "${link.target}" escapes the workspace`,
          link.line,
        ),
      );
      continue;
    }
    const target = resolve(workspace, normalized);
    if (!existsSync(target)) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.RELATIVE_LINK_BROKEN,
          `Relative link "${link.target}" does not resolve inside the workspace`,
          link.line,
        ),
      );
    }
  }
  return violations;
}
