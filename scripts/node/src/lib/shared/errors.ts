import type { ExitCodeValue } from "./exit-codes.ts";

export function formatError(message: string): string {
  return message.startsWith("Error: ") ? `${message}\n` : `Error: ${message}\n`;
}

export function die(message: string, code: ExitCodeValue | number): never {
  process.stderr.write(formatError(message));
  return process.exit(code);
}
