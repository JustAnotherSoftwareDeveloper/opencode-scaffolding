import { existsSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { cli } from "cleye";
import {
  LintExitCode,
  type LintExitCodeValue,
  type LintProfile,
  type LintResult,
  PathStreamError,
  formatResults,
  lintDirectory,
  lintFile,
  lintSkillPathStream,
} from "../lib/lint-md/index.ts";
import { formatError } from "../lib/shared/index.ts";

export interface CliIo {
  stderr: (text: string) => void;
}

interface ParsedArgs {
  _: string[] & { inputPath?: string };
  flags: { pathsFrom?: string; profile?: string };
}

const PROFILE_VALUES: readonly LintProfile[] = ["generic", "proposal", "skill"];

const FLAGS = {
  pathsFrom: {
    type: String,
    description: "Read a NUL-separated selected path list and lint it with the skill profile.",
  },
  profile: {
    type: String,
    description: "Lint profile: generic, proposal, or skill.",
  },
};

function parseProfile(value: string | undefined): LintProfile | undefined {
  if (value === undefined) return undefined;
  if (PROFILE_VALUES.includes(value as LintProfile)) {
    return value as LintProfile;
  }
  throw new PathStreamError(
    `unknown lint profile: ${value}. Expected generic, proposal, or skill.`,
  );
}

async function lintTarget(
  targetPath: string | undefined,
  profile: LintProfile | undefined,
): Promise<LintResult[]> {
  if (!targetPath) {
    throw new PathStreamError(
      "no target file or directory specified. Usage: bun run --cwd scripts/node lint:md -- <target>",
    );
  }
  if (profile === "skill") {
    throw new PathStreamError("the skill profile requires --paths-from <file>");
  }
  const resolvedPath = resolve(targetPath);
  if (!existsSync(resolvedPath)) {
    throw new PathStreamError(`path not found: ${resolvedPath}`);
  }
  if (statSync(resolvedPath).isDirectory()) {
    return [await lintDirectory(resolvedPath)];
  }
  return [await lintFile(resolvedPath, profile ?? "generic")];
}

export async function runLintMd(
  userArgv: string[],
  io: CliIo = { stderr: (text) => process.stderr.write(text) },
): Promise<LintExitCodeValue> {
  const argv = cli(
    {
      name: "lint-md",
      version: "1.0.0",
      parameters: ["[input-path]"],
      flags: FLAGS,
    },
    undefined,
    userArgv,
  ) as unknown as ParsedArgs;

  let results: LintResult[];
  try {
    const requestedProfile = parseProfile(argv.flags.profile);
    const pathsFrom = argv.flags.pathsFrom;
    const positional = argv._.inputPath ?? argv._[0];

    if (pathsFrom !== undefined) {
      if (positional !== undefined) {
        throw new PathStreamError("--paths-from cannot be combined with a positional path");
      }
      if (requestedProfile !== undefined && requestedProfile !== "skill") {
        throw new PathStreamError("--paths-from requires the skill profile");
      }
      results = await lintSkillPathStream(pathsFrom);
    } else {
      results = await lintTarget(positional, requestedProfile);
    }
  } catch (err) {
    if (err instanceof PathStreamError) {
      io.stderr(formatError(err.message));
      return LintExitCode.INVALID_INPUT;
    }
    const message = err instanceof Error ? err.message : String(err);
    io.stderr(formatError(`lint processing failed: ${message}`));
    return LintExitCode.CONFIG_ERROR;
  }

  const output = formatResults(results);
  if (!output) return LintExitCode.CLEAN;

  io.stderr(`${output}\n`);
  return LintExitCode.VIOLATIONS;
}

if (import.meta.main) process.exit(await runLintMd(process.argv.slice(2)));
