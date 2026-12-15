export const ExitCode = {
  OK: 0,
  RUNTIME_ERROR: 1,
  USAGE_ERROR: 2,
  ENVIRONMENT_ERROR: 3,
} as const;

export type ExitCodeValue = (typeof ExitCode)[keyof typeof ExitCode];
