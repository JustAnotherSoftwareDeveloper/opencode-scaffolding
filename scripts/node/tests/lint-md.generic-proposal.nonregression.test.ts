import { describe, expect, test } from 'bun:test'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { lintDirectory, lintFile } from '../src/lib/lint-md/core.ts'

/**
 * Nonregression coverage for the generic and proposal lint contracts.
 *
 * These contracts are independent of the `skill` profile (PLACE-001 and
 * TABLE-001) and of legacy validator retirement. The assertions below exercise
 * only the generic remark pipeline, the proposal workspace validator, and the
 * CLI dispatch around them, so they hold whether or not the legacy validators
 * are ever retired.
 */

const GENERIC_RULE_IDS = ['no-tables', 'no-duplicate-headings', 'no-heading-punctuation'] as const
const SKILL_RULE_IDS = ['PLACE-001', 'TABLE-001'] as const

const cliPath = join(import.meta.dir, '../src/cli/lint-md.ts')
const fixturesDir = join(import.meta.dir, 'fixtures', 'proposal-workspaces')

function withTempDir(fn: (dir: string) => Promise<void>): Promise<void> {
  const dir = mkdtempSync(join(tmpdir(), 'lint-md-generic-proposal-nonregression-'))
  return fn(dir).finally(() => rmSync(dir, { recursive: true, force: true }))
}

function withTempDirSync(fn: (dir: string) => void): void {
  const dir = mkdtempSync(join(tmpdir(), 'lint-md-generic-proposal-cli-'))
  try {
    fn(dir)
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
}

function runCli(args: string[]) {
  return Bun.spawnSync(['bun', 'run', cliPath, ...args], { env: { ...process.env } })
}

function ruleIds(result: { violations: Array<{ ruleId: string }> }): string[] {
  return result.violations.map((violation) => violation.ruleId)
}

function expectNoSkillOrProposalRules(ids: string[]): void {
  for (const id of SKILL_RULE_IDS) {
    expect(ids).not.toContain(id)
  }
  expect(ids.some((id) => id.startsWith('proposal/'))).toBe(false)
}

describe('generic lint contract', () => {
  test('the default profile applies the generic remark rules', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'mixed.md')
      writeFileSync(
        filePath,
        ['# Heading!', '', '| A | B |', '|---|---|', '| 1 | 2 |', '', '# Heading!', ''].join('\n'),
      )

      const result = await lintFile(filePath)

      expect(result.filePath).toBe(filePath)
      for (const ruleId of GENERIC_RULE_IDS) {
        expect(ruleIds(result)).toContain(ruleId)
      }
      expectNoSkillOrProposalRules(ruleIds(result))
    })
  })

  test('the explicit generic profile matches the default profile', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'mixed.md')
      writeFileSync(
        filePath,
        ['# Heading!', '', '| A | B |', '|---|---|', '| 1 | 2 |', '', '# Heading!', ''].join('\n'),
      )

      const defaultResult = await lintFile(filePath)
      const explicitResult = await lintFile(filePath, 'generic')

      expect(ruleIds(explicitResult)).toEqual(ruleIds(defaultResult))
      expect(explicitResult.violations).toEqual(defaultResult.violations)
    })
  })

  test('a live placeholder marker stays clean under the generic profile', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'placeholder.md')
      writeFileSync(filePath, '# Title\n\nA <<slot>> here.\n')

      const result = await lintFile(filePath)

      expect(result.violations).toHaveLength(0)
    })
  })

  test('a table uses the generic no-tables rule, not TABLE-001', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'table.md')
      writeFileSync(filePath, '# Heading\n\n| A | B |\n|---|---|\n| 1 | 2 |\n')

      const ids = ruleIds(await lintFile(filePath))

      expect(ids).toContain('no-tables')
      expect(ids).not.toContain('TABLE-001')
      expect(ids).not.toContain('PLACE-001')
    })
  })

  test('a clean generic document produces no violations', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'clean.md')
      writeFileSync(filePath, '# Heading\n\nSome paragraph text.\n\n## Subheading\n\nMore text.\n')

      const result = await lintFile(filePath)

      expect(result.violations).toHaveLength(0)
      expect(result.filePath).toBe(filePath)
    })
  })
})

describe('proposal lint contract', () => {
  test('a valid proposal workspace produces no violations', async () => {
    const result = await lintDirectory(join(fixturesDir, 'valid-short'))

    expect(result.violations).toHaveLength(0)
    expect(result.filePath).toBe(join(fixturesDir, 'valid-short', 'PROPOSAL.md'))
  })

  test('a missing required H2 produces a proposal invalid-h2-order diagnostic', async () => {
    const ids = ruleIds(await lintDirectory(join(fixturesDir, 'missing-heading')))

    expect(ids).toContain('proposal/invalid-h2-order')
    for (const id of SKILL_RULE_IDS) {
      expect(ids).not.toContain(id)
    }
  })

  test('the proposal file profile keeps the generic markdown rule ids', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'PROPOSAL.md')
      writeFileSync(filePath, '# Proposal\n\n| A | B |\n|---|---|\n| 1 | 2 |\n')

      const result = await lintFile(filePath, 'proposal')

      expect(ruleIds(result)).toContain('no-tables')
      expect(ruleIds(result)).not.toContain('TABLE-001')
    })
  })

  test('a proposal workspace combines workspace and markdown diagnostics', async () => {
    await withTempDir(async (dir) => {
      const content = readFileSync(join(fixturesDir, 'valid-short', 'PROPOSAL.md'), 'utf8')
      writeFileSync(
        join(dir, 'PROPOSAL.md'),
        content.replace(
          'Adopt the proposal workflow for all planning tasks.',
          '| Col A | Col B |\n|-------|-------|\n| a     | b     |',
        ),
      )
      writeFileSync(join(dir, 'source.md'), '# Source\n')

      const ids = ruleIds(await lintDirectory(dir))

      expect(ids).toContain('no-tables')
      expect(ids.every((id) => id === 'no-tables' || id.startsWith('proposal/'))).toBe(true)
      expectNoSkillOrProposalRules(ids.filter((id) => !id.startsWith('proposal/')))
    })
  })
})

describe('lint-md CLI generic contract', () => {
  test('a clean generic file exits 0 with no stderr output', () => {
    withTempDirSync((dir) => {
      const filePath = join(dir, 'clean.md')
      writeFileSync(filePath, '# Valid Heading\n\nSome content.\n')

      const result = runCli(['--', filePath])

      expect(result.exitCode).toBe(0)
      expect(result.stderr.toString()).toBe('')
    })
  })

  test('a duplicate heading exits 1 with the generic rule id on stderr', () => {
    withTempDirSync((dir) => {
      const filePath = join(dir, 'duplicate.md')
      writeFileSync(filePath, '# Duplicate\n\nContent\n\n# Duplicate\n')

      const result = runCli(['--', filePath])

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).toContain('no-duplicate-headings')
      expect(result.stderr.toString()).not.toContain('TABLE-001')
    })
  })

  test('a generic table exits 1 with no-tables and not TABLE-001', () => {
    withTempDirSync((dir) => {
      const filePath = join(dir, 'table.md')
      writeFileSync(filePath, '# Heading\n\n| A | B |\n|---|---|\n| 1 | 2 |\n')

      const result = runCli(['--', filePath])

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).toContain('no-tables')
      expect(result.stderr.toString()).not.toContain('TABLE-001')
    })
  })

  test('an explicit --profile generic keeps the generic exit behavior', () => {
    withTempDirSync((dir) => {
      const filePath = join(dir, 'table.md')
      writeFileSync(filePath, '# Heading\n\n| A | B |\n|---|---|\n| 1 | 2 |\n')

      const result = runCli(['--profile', 'generic', '--', filePath])

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).toContain('no-tables')
    })
  })

  test('omitting the target exits 1 with the cleye usage error', () => {
    const result = runCli([])

    expect(result.exitCode).toBe(1)
    expect(result.stderr.toString()).toContain('Missing required parameter')
  })

  test('a nonexistent path exits 3 with a path-not-found error', () => {
    const result = runCli(['--', '/nonexistent/path/file.md'])

    expect(result.exitCode).toBe(3)
    expect(result.stderr.toString()).toContain('path not found')
  })

  test('an unknown profile exits 3 without changing profile names', () => {
    const result = runCli(['--profile', 'bogus', '--', '/nonexistent/path/file.md'])

    expect(result.exitCode).toBe(3)
    expect(result.stderr.toString()).toContain(
      'unknown lint profile: bogus. Expected generic, proposal, or skill.',
    )
  })
})

describe('lint-md CLI proposal contract', () => {
  test('a valid proposal workspace exits 0 with no stderr output', () => {
    const result = runCli(['--', join(fixturesDir, 'valid-short')])

    expect(result.exitCode).toBe(0)
    expect(result.stderr.toString()).toBe('')
  })

  test('a proposal workspace violation exits 1 with the proposal rule id', () => {
    const result = runCli(['--', join(fixturesDir, 'missing-heading')])

    expect(result.exitCode).toBe(1)
    expect(result.stderr.toString()).toContain('proposal/invalid-h2-order')
    expect(result.stderr.toString()).not.toContain('TABLE-001')
    expect(result.stderr.toString()).not.toContain('PLACE-001')
  })

  test('a proposal file with a table exits 1 on the markdown pipeline', () => {
    withTempDirSync((dir) => {
      const filePath = join(dir, 'PROPOSAL.md')
      writeFileSync(filePath, '# Proposal\n\n| A | B |\n|---|---|\n| 1 | 2 |\n')

      const result = runCli(['--profile', 'proposal', '--', filePath])

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).toContain('no-tables')
      expect(result.stderr.toString()).not.toContain('TABLE-001')
    })
  })

  test('the skill profile remains a separate caller that requires --paths-from', () => {
    const result = runCli(['--profile', 'skill', '--', join(fixturesDir, 'valid-short')])

    expect(result.exitCode).toBe(3)
    expect(result.stderr.toString()).toContain('the skill profile requires --paths-from')
  })
})
