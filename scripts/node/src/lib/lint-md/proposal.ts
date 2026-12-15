import { existsSync, lstatSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { validateProposalFrontmatter } from "./proposal-frontmatter.ts";
import { validateProposalLinks, validateProposalSources } from "./proposal-sources.ts";
import { validateProposalStructure } from "./proposal-structure.ts";
import { type LintResult, PROPOSAL_RULE_IDS, createViolation } from "./types.ts";

export async function lintProposalWorkspace(dirPath: string): Promise<LintResult> {
  const workspace = resolve(dirPath);
  const proposalPath = join(workspace, "PROPOSAL.md");

  if (!existsSync(proposalPath)) {
    return {
      filePath: proposalPath,
      violations: [
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.MISSING_PROPOSAL,
          "Proposal workspace must contain a regular PROPOSAL.md file",
        ),
      ],
    };
  }
  const proposalInfo = lstatSync(proposalPath);
  if (proposalInfo.isSymbolicLink()) {
    return {
      filePath: proposalPath,
      violations: [
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.PROPOSAL_UNSAFE_SYMLINK,
          "Proposal workspace must not use a symbolic link for PROPOSAL.md",
        ),
      ],
    };
  }
  if (!proposalInfo.isFile()) {
    return {
      filePath: proposalPath,
      violations: [
        createViolation(
          proposalPath,
          PROPOSAL_RULE_IDS.MISSING_PROPOSAL,
          "Proposal workspace must contain a regular PROPOSAL.md file",
        ),
      ],
    };
  }

  const content = readFileSync(proposalPath, "utf-8");
  const { frontmatter, violations: frontmatterViolations } = validateProposalFrontmatter(
    proposalPath,
    content,
  );
  const structureViolations = validateProposalStructure(workspace, proposalPath, content);
  const sourceViolations = validateProposalSources(workspace, proposalPath, content, frontmatter);
  const linkViolations = validateProposalLinks(workspace, proposalPath, content);

  return {
    filePath: proposalPath,
    violations: [
      ...frontmatterViolations,
      ...structureViolations,
      ...sourceViolations,
      ...linkViolations,
    ],
  };
}
