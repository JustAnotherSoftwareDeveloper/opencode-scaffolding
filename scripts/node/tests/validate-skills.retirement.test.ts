import { describe, expect, test } from 'bun:test'
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { lintDirectory, lintFile } from '../src/lib/lint-md/core.ts'

/**
 * Retirement evidence for the JavaScript skill validator.
 *
 * The validator and its identical skill-architect schema mirror are retired;
 * the canonical package schema is the only selection schema. These checks
 * hold the removed paths absent while proving the surviving Bun skill,
 * generic, and proposal profiles still accept valid documents.
 */

const repoRoot = join(import.meta.dir, '../../..')
const fixturesDir = join(import.meta.dir, 'fixtures', 'proposal-workspaces')

function withTempDir(fn: (dir: string) => Promise<void>): Promise<void> {
  const dir = mkdtempSync(join(tmpdir(), 'validate-skills-retirement-'))
  return fn(dir).finally(() => rmSync(dir, { recursive: true, force: true }))
}

describe('retired JavaScript validator paths', () => {
  test('the JavaScript validator is absent', () => {
    expect(existsSync(join(repoRoot, 'scripts/validate-skills.js'))).toBe(false)
  })

  test('the skill-architect schema mirror is absent', () => {
    expect(
      existsSync(
        join(
          repoRoot,
          'skills/skill-architect/references/skill-selection-profile.schema.json',
        ),
      ),
    ).toBe(false)
  })

  test('the canonical package schema remains', () => {
    expect(
      existsSync(
        join(
          repoRoot,
          'scripts/python/src/lib/skill_metadata/skill-selection.schema.json',
        ),
      ),
    ).toBe(true)
  })
})

describe('surviving Bun lint profiles', () => {
  test('the skill profile accepts a clean document and still applies TABLE-001', async () => {
    await withTempDir(async (dir) => {
      const cleanPath = join(dir, 'SKILL.md')
      writeFileSync(cleanPath, ['# Title', '', 'Clean body.', ''].join('\n'))

      const clean = await lintFile(cleanPath, 'skill')
      expect(clean.violations).toHaveLength(0)

      const tablePath = join(dir, 'table.md')
      writeFileSync(tablePath, ['# Title', '', '| A | B |', '|---|---|', ''].join('\n'))

      const table = await lintFile(tablePath, 'skill')
      expect(table.violations.map((violation) => violation.ruleId)).toEqual(['TABLE-001'])
    })
  })

  test('the generic profile still lints a clean document', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'clean.md')
      writeFileSync(
        filePath,
        ['# Heading', '', 'Paragraph.', '', '## Subheading', '', 'More text.', ''].join('\n'),
      )

      const result = await lintFile(filePath)
      expect(result.violations).toHaveLength(0)
    })
  })

  test('the proposal profile still accepts the valid-short workspace', async () => {
    const result = await lintDirectory(join(fixturesDir, 'valid-short'))
    expect(result.violations).toHaveLength(0)
  })
})
