import type { LintResult, Violation } from "./types.ts";

export function formatViolation(
  filePath: string,
  line: number | null,
  column: number | null,
  ruleId: string,
  message: string,
): string {
  const location = line != null ? `:${line}${column != null ? `:${column}` : ""}` : "";
  return `${filePath}${location}  ${ruleId}  ${message}`;
}

export function formatResults(results: LintResult[]): string {
  return results
    .flatMap((result) => result.violations)
    .map((v: Violation) => formatViolation(v.filePath, v.line, v.column, v.ruleId, v.message))
    .join("\n");
}
