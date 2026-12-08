import { existsSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { cli } from "cleye";
import { type LintResult, lintDirectory, lintFile } from "../lib/lint-md/core.ts";
import type { LintProfile } from "../lib/lint-md/rules.ts";
import { PathStreamError, lintSkillPathStream } from "../lib/lint-md/skill.ts";
import { ExitCode } from "../lib/shared/exit-codes.ts";
import { die, formatViolation } from "../lib/shared/format.ts";

interface ParsedArgs {
  _: string[] & { inputPath?: string };
  flags: { pathsFrom?: string; profile?: string };
}

const PROFILE_VALUES: readonly LintProfile[] = ["generic", "proposal", "skill"];

// Bun strips a leading `--` after the script path. Pass the remaining argv to
// cleye unchanged so an explicit end-of-flags marker still lets a positional
// filename that starts with `-` reach the program. Only flags before `--`
// select the stream mode.
const userArgv = process.argv.slice(2);
const endOfFlags = userArgv.indexOf("--");
const optionArgv = endOfFlags === -1 ? userArgv : userArgv.slice(0, endOfFlags);
const hasPathsFrom = optionArgv.some(
  (argument) => argument === "--paths-from" || argument.startsWith("--paths-from="),
);

const flags = {
  pathsFrom: {
    type: String,
    description: "Read a NUL-separated selected path list and lint it with the skill profile.",
  },
  profile: {
    type: String,
    description: "Lint profile: generic, proposal, or skill.",
  },
};

const argv = (hasPathsFrom
  ? cli({ name: "lint-md", version: "1.0.0", parameters: [], flags }, undefined, userArgv)
  : cli(
      {
        name: "lint-md",
        version: "1.0.0",
        parameters: ["<input-path>"],
        flags,
      },
      undefined,
      userArgv,
    )) as unknown as ParsedArgs;

function parseProfile(value: string | undefined): LintProfile | undefined {
  if (value === undefined) return undefined;
  if (PROFILE_VALUES.includes(value as LintProfile)) {
    return value as LintProfile;
  }
  die(
    `Error: unknown lint profile: ${value}. Expected generic, proposal, or skill.`,
    ExitCode.INVALID_INPUT,
  );
}

function formatResults(results: LintResult[]): string {
  return results
    .flatMap((result) => result.violations)
    .map((violation) =>
      formatViolation(
        violation.filePath,
        violation.line,
        violation.column,
        violation.ruleId,
        violation.message,
      ),
    )
    .join("\n");
}

async function lintPath(
  targetPath: string | undefined,
  profile: LintProfile | undefined,
): Promise<LintResult[]> {
  if (!targetPath) {
    die(
      "Error: no target file or directory specified. Usage: bun run --cwd scripts/node lint:md -- <target>",
      ExitCode.INVALID_INPUT,
    );
  }

  if (profile === "skill") {
    die("Error: the skill profile requires --paths-from <file>", ExitCode.INVALID_INPUT);
  }

  const resolvedPath = resolve(targetPath);
  if (!existsSync(resolvedPath)) {
    die(`Error: path not found: ${resolvedPath}`, ExitCode.INVALID_INPUT);
  }

  if (statSync(resolvedPath).isDirectory()) {
    return [await lintDirectory(resolvedPath)];
  }
  return [await lintFile(resolvedPath, profile ?? "generic")];
}

async function main(): Promise<void> {
  const requestedProfile = parseProfile(argv.flags.profile);
  const pathsFrom = argv.flags.pathsFrom;
  const positional = argv._.inputPath ?? argv._[0];

  let results: LintResult[];
  try {
    if (pathsFrom !== undefined) {
      if (positional !== undefined) {
        die(
          "Error: --paths-from cannot be combined with a positional path",
          ExitCode.INVALID_INPUT,
        );
      }
      if (requestedProfile !== undefined && requestedProfile !== "skill") {
        die("Error: --paths-from requires the skill profile", ExitCode.INVALID_INPUT);
      }
      results = await lintSkillPathStream(pathsFrom);
    } else {
      results = await lintPath(positional, requestedProfile);
    }
  } catch (err) {
    if (err instanceof PathStreamError) {
      die(`Error: ${err.message}`, ExitCode.INVALID_INPUT);
    }
    const message = err instanceof Error ? err.message : String(err);
    die(`Error: lint processing failed: ${message}`, ExitCode.CONFIG_ERROR);
  }

  const output = formatResults(results);
  if (!output) process.exit(ExitCode.CLEAN);

  process.stderr.write(`${output}\n`);
  process.exit(ExitCode.VIOLATIONS);
}

await main();
