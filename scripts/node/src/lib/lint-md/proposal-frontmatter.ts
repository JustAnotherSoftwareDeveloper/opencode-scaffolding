import { parse as parseYaml } from "yaml";
import { PROPOSAL_RULE_IDS, type Violation, createViolation } from "./types.ts";

const REQUIRED_FRONTMATTER_FIELDS = [
  "title",
  "slug",
  "created",
  "created-at",
  "status",
  "readiness",
  "source-documents",
] as const;

const VALID_READINESS = ["not-ready", "review-ready", "decision-ready"] as const;

export interface ParsedFrontmatter {
  data: Record<string, unknown> | null;
  line: number;
  error: string | null;
}

export function parseFrontmatter(content: string): ParsedFrontmatter {
  const lines = content.split("\n");
  if (lines[0]?.trim() !== "---") {
    return { data: null, line: 1, error: null };
  }
  const end = lines.findIndex((line, index) => index > 0 && line.trim() === "---");
  if (end === -1) return { data: null, line: 1, error: "Frontmatter has no closing delimiter" };
  try {
    const parsed = parseYaml(lines.slice(1, end).join("\n"));
    const isMapping = parsed !== null && typeof parsed === "object" && !Array.isArray(parsed);
    return {
      data: isMapping ? (parsed as Record<string, unknown>) : null,
      line: 1,
      error: isMapping ? null : "Frontmatter must be a mapping",
    };
  } catch (error) {
    return {
      data: null,
      line: 1,
      error: error instanceof Error ? error.message : String(error),
    };
  }
}

export function validateProposalFrontmatter(
  proposalPath: string,
  content: string,
): { frontmatter: Record<string, unknown> | null; violations: Violation[] } {
  const violations: Violation[] = [];
  const parsed = parseFrontmatter(content);
  if (parsed.error) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.INVALID_YAML,
        `Invalid proposal frontmatter: ${parsed.error}`,
        parsed.line,
      ),
    );
  }
  const frontmatter = parsed.data;
  if (!frontmatter) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.MISSING_FRONTMATTER_FIELD,
        "Valid YAML frontmatter delimited by --- is required",
        1,
      ),
    );
    return { frontmatter: null, violations };
  }

  for (const field of REQUIRED_FRONTMATTER_FIELDS) {
    const value = frontmatter[field];
    if (!(field in frontmatter) || value === null || value === "") {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.MISSING_FRONTMATTER_FIELD,
          `Missing required frontmatter field: ${field}`,
          1,
        ),
      );
    }
  }
  if (
    typeof frontmatter.readiness !== "string" ||
    !VALID_READINESS.includes(frontmatter.readiness as (typeof VALID_READINESS)[number])
  ) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.INVALID_READINESS,
        `Readiness must be one of: ${VALID_READINESS.join(", ")}`,
        1,
      ),
    );
  }
  if (typeof frontmatter.status !== "string" || !frontmatter.status.trim()) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.MISSING_STATUS,
        "Status must not be empty",
        1,
      ),
    );
  }

  return { frontmatter, violations };
}
