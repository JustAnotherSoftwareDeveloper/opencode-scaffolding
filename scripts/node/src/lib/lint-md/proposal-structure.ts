import { readdirSync } from "node:fs";
import type { Root } from "mdast";
import { remark } from "remark";
import {
  extractHeadings,
  extractLinks,
  headingToAnchor,
  sectionText,
  withoutFrontmatter,
} from "./markdown.ts";
import { PROPOSAL_RULE_IDS, type Violation, createViolation } from "./types.ts";

const REQUIRED_H2S = [
  "Table of Contents",
  "Recommendation",
  "Technical Rationale",
  "Questions",
  "Options Considered",
  "Implementation Details",
  "Verification Criteria",
  "Sources",
] as const;

const LEGACY_ROOT_ARTIFACT =
  /^(?:0[1-9]-.+|10-implementation\.md|11-supporting-sources\.md|implementation\.md|INDEX\.md|metadata\.md)$/i;

export function validateProposalStructure(
  workspace: string,
  proposalPath: string,
  content: string,
): Violation[] {
  const violations: Violation[] = [];
  const headings = extractHeadings(remark().parse(withoutFrontmatter(content)) as Root);
  const h2s = headings.filter((heading) => heading.depth === 2);
  const h2Names = h2s.map((heading) => heading.text);

  const seenHeadings = new Set<string>();
  for (const heading of h2s) {
    if (seenHeadings.has(heading.text)) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.DUPLICATE_HEADING,
          `Duplicate H2 heading: "${heading.text}"`,
          heading.line,
        ),
      );
    }
    seenHeadings.add(heading.text);
  }

  for (const required of REQUIRED_H2S) {
    if (!h2Names.includes(required)) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.INVALID_H2_ORDER,
          `Missing required H2 heading: "${required}"`,
        ),
      );
    }
  }
  const requiredPositions = REQUIRED_H2S.map((heading) => h2Names.indexOf(heading));
  if (
    requiredPositions.every((position) => position >= 0) &&
    requiredPositions.some(
      (position, index) => index > 0 && position < requiredPositions[index - 1],
    )
  ) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.INVALID_H2_ORDER,
        "Required H2 headings are not in canonical order",
      ),
    );
  }

  const questions = h2Names.indexOf("Questions");
  const options = h2Names.indexOf("Options Considered");
  for (const heading of h2s) {
    if (!REQUIRED_H2S.includes(heading.text as (typeof REQUIRED_H2S)[number])) {
      const index = h2Names.indexOf(heading.text);
      if (questions === -1 || options === -1 || index <= questions || index >= options) {
        violations.push(
          createViolation(
            proposalPath,
            PROPOSAL_RULE_IDS.INVALID_H2_ORDER,
            `Optional H2 "${heading.text}" must appear between Questions and Options Considered`,
            heading.line,
          ),
        );
      }
    }
  }

  const toc = sectionText(content, "Table of Contents");
  const tocLinks = toc ? extractLinks(toc.text, toc.line + 1) : [];
  const tocEntries = tocLinks
    .filter((link) => link.target.startsWith("#"))
    .map((link) => ({ anchor: link.target.slice(1), line: link.line }));
  const tocSeen = new Set<string>();
  for (const entry of tocEntries) {
    if (tocSeen.has(entry.anchor)) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.TOC_DUPLICATE_ENTRY,
          `TOC anchor "#${entry.anchor}" appears more than once`,
          entry.line,
        ),
      );
    }
    tocSeen.add(entry.anchor);
    if (entry.anchor === "table-of-contents") {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.TOC_SELF_LINK,
          "Table of Contents must not link to itself",
          entry.line,
        ),
      );
    }
    if (!headings.some((heading) => headingToAnchor(heading.text) === entry.anchor)) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.TOC_STALE_ENTRY,
          `TOC anchor "#${entry.anchor}" does not match a heading`,
          entry.line,
        ),
      );
    }
  }

  const expectedTocAnchors = h2s
    .filter((heading) => heading.text !== "Table of Contents")
    .map((heading) => headingToAnchor(heading.text));
  for (const anchor of expectedTocAnchors) {
    if (!tocEntries.some((entry) => entry.anchor === anchor)) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.TOC_MISSING_ENTRY,
          `H2 anchor "#${anchor}" is missing from the Table of Contents`,
          toc?.line ?? null,
        ),
      );
    }
  }

  const actualTocH2Order = tocEntries
    .map((entry) => entry.anchor)
    .filter((anchor) => expectedTocAnchors.includes(anchor));
  if (
    actualTocH2Order.length === expectedTocAnchors.length &&
    actualTocH2Order.some((anchor, index) => anchor !== expectedTocAnchors[index])
  ) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.TOC_WRONG_ORDER,
        "Table of Contents H2 entries are not in document order",
        toc?.line ?? null,
      ),
    );
  }

  if (/\{\{[^{}]+\}\}/.test(content)) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.UNRESOLVED_PLACEHOLDER,
        "Published proposal contains an unresolved template placeholder",
      ),
    );
  }
  if (/<!--[\s\S]*?-->/.test(content)) {
    violations.push(
      createViolation(
        proposalPath,
        PROPOSAL_RULE_IDS.PUBLICATION_COMMENT,
        "Published proposal contains an authoring comment",
      ),
    );
  }
  for (const entry of readdirSync(workspace, { withFileTypes: true })) {
    if (entry.isFile() && LEGACY_ROOT_ARTIFACT.test(entry.name)) {
      violations.push(
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.LEGACY_ARTIFACT,
          `Legacy authored artifact is not allowed: ${entry.name}`,
        ),
      );
    }
  }
  return violations;
}
