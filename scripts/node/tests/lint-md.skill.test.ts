import { describe, expect, test } from 'bun:test'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { lintFile } from '../src/lib/lint-md/core.ts'
import {
  PathStreamError,
  decodeSelectedPaths,
  lintSkillDocument,
  lintSkillPathStream,
} from '../src/lib/lint-md/skill.ts'

function withTempDir(fn: (dir: string) => Promise<void>): Promise<void> {
  const dir = mkdtempSync(join(tmpdir(), 'lint-md-skill-test-'))
  return fn(dir).finally(() => rmSync(dir, { recursive: true, force: true }))
}

function writeStream(dir: string, paths: string[]): string {
  const streamPath = join(dir, 'selected-paths.bin')
  const payload = paths.map((path) => `${path}\0`).join('')
  writeFileSync(streamPath, Buffer.from(payload, 'utf8'))
  return streamPath
}

describe('skill profile rule ownership', () => {
  test('a live table fails TABLE-001 and does not emit generic rules', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(
        filePath,
        ['# Duplicate', '', '| A | B |', '|---|---|', '| 1 | 2 |', '', '# Duplicate', ''].join(
          '\n',
        ),
      )

      const result = await lintFile(filePath, 'skill')

      expect(result.violations.map((violation) => violation.ruleId)).toEqual(['TABLE-001'])
      expect(result.violations[0]?.line).toBe(3)
      expect(result.violations[0]?.column).toBe(1)
    })
  })

  test('a fenced table sample passes', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(
        filePath,
        ['# Title', '', '```markdown', '| A | B |', '|---|---|', '| 1 | 2 |', '```', ''].join('\n'),
      )

      const result = await lintSkillDocument(filePath)
      expect(result.violations).toHaveLength(0)
    })
  })

  test('an indented code sample passes', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['# Title', '', '    <<slot>>', ''].join('\n'))

      const result = await lintSkillDocument(filePath)
      expect(result.violations).toHaveLength(0)
    })
  })
})

describe('PLACE-001 placeholders', () => {
  test('a literal marker in live prose fails with its line and column', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['# Title', '', 'A <<slot>> here.', ''].join('\n'))

      const result = await lintSkillDocument(filePath)

      expect(result.violations).toHaveLength(1)
      expect(result.violations[0]?.ruleId).toBe('PLACE-001')
      expect(result.violations[0]?.line).toBe(3)
      expect(result.violations[0]?.column).toBe(3)
    })
  })

  test('inline code and fenced code markers pass', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(
        filePath,
        ['# Title', '', 'Use `<<slot>>` in the template.', '', '```text', '<<other>>', '```', ''].join(
          '\n',
        ),
      )

      const result = await lintSkillDocument(filePath)
      expect(result.violations).toHaveLength(0)
    })
  })

  test('a marker in an HTML comment passes', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['# Title', '', '<!-- <<slot>> -->', ''].join('\n'))

      const result = await lintSkillDocument(filePath)
      expect(result.violations).toHaveLength(0)
    })
  })

  test('frontmatter markers are not live prose', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(
        filePath,
        [
          '---',
          'description: <<slot>>',
          'notes: |',
          '  <<other>>',
          '---',
          '',
          '# Title',
          '',
          'Body text.',
          '',
        ].join('\n'),
      )

      const result = await lintSkillDocument(filePath)
      expect(result.violations).toHaveLength(0)
    })
  })

  test('a setext heading is not mistaken for a frontmatter delimiter', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['<<slot>>', '---', ''].join('\n'))

      const result = await lintSkillDocument(filePath)

      expect(result.violations).toHaveLength(1)
      expect(result.violations[0]?.ruleId).toBe('PLACE-001')
      expect(result.violations[0]?.line).toBe(1)
      expect(result.violations[0]?.column).toBe(1)
    })
  })

  test('a leading thematic break does not mask a later setext body', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(
        filePath,
        ['---', '', 'Setext title with <<slot>>', '---', ''].join('\n'),
      )

      const result = await lintSkillDocument(filePath)

      expect(result.violations).toHaveLength(1)
      expect(result.violations[0]?.ruleId).toBe('PLACE-001')
      expect(result.violations[0]?.line).toBe(3)
      expect(result.violations[0]?.column).toBe(19)
    })
  })

  test('HTML attributes, link metadata, and an unclosed comment do not trigger', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(
        filePath,
        [
          '<span title="<<slot>>">visible</span>',
          '',
          '[label](https://example.com/<<slot>>)',
          '',
          '[id]: https://example.com/<<slot>>',
          '',
          '<!-- <<slot>>',
          '',
        ].join('\n'),
      )

      const result = await lintSkillDocument(filePath)
      expect(result.violations).toHaveLength(0)
    })
  })

  test('a placeholder in a visible link label triggers at its source position', async () => {
    await withTempDir(async (dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['[<<slot>>](target.md)', ''].join('\n'))

      const result = await lintSkillDocument(filePath)

      expect(result.violations).toHaveLength(1)
      expect(result.violations[0]?.ruleId).toBe('PLACE-001')
      expect(result.violations[0]?.line).toBe(1)
      expect(result.violations[0]?.column).toBe(2)
    })
  })

  test('a selected path is consumed even when its spelling looks excluded', async () => {
    await withTempDir(async (dir) => {
      writeFileSync(join(dir, 'SKILL.md'), '# Skill\n')
      const excludedDir = join(dir, 'examples')
      mkdirSync(excludedDir)
      const filePath = join(excludedDir, 'sample.template.md')
      writeFileSync(filePath, ['# Example', '', '| A | B |', '|---|---|', '<<slot>>', ''].join('\n'))

      const result = await lintSkillDocument(filePath)
      const ruleIds = result.violations.map((violation) => violation.ruleId)

      expect(ruleIds).toContain('TABLE-001')
      expect(ruleIds).toContain('PLACE-001')
    })
  })
})

describe('selected-path stream', () => {
  test('decodes a complete NUL-terminated list', () => {
    expect(decodeSelectedPaths(Buffer.from('one.md\0two.md\0'))).toEqual(['one.md', 'two.md'])
  })

  test('rejects a partial nonempty stream', () => {
    expect(() => decodeSelectedPaths(Buffer.from('one.md\0two.md'))).toThrow(PathStreamError)
  })

  test('rejects an empty entry', () => {
    expect(() => decodeSelectedPaths(Buffer.from('one.md\0\0'))).toThrow(PathStreamError)
  })

  test('rejects an empty stream', () => {
    expect(() => decodeSelectedPaths(Buffer.alloc(0))).toThrow(PathStreamError)
  })

  test('rejects invalid UTF-8 instead of substituting a path spelling', () => {
    const stream = Buffer.concat([
      Buffer.from('one.md\0', 'utf8'),
      Buffer.from([0xff]),
      Buffer.from([0]),
    ])

    expect(() => decodeSelectedPaths(stream)).toThrow(PathStreamError)
  })

  test('a malformed nonempty stream is rejected before any document is read', async () => {
    await withTempDir(async (dir) => {
      const validPath = join(dir, 'SKILL.md')
      writeFileSync(validPath, ['# Title', '', '| A | B |', '|---|---|', ''].join('\n'))
      const streamPath = join(dir, 'malformed.bin')
      writeFileSync(streamPath, Buffer.from(`${validPath}\0partial`, 'utf8'))

      await expect(lintSkillPathStream(streamPath)).rejects.toThrow(PathStreamError)
    })
  })

  test('lints every selected document in stream order', async () => {
    await withTempDir(async (dir) => {
      const cleanPath = join(dir, 'SKILL.md')
      const tablePath = join(dir, 'reference.md')
      writeFileSync(cleanPath, ['# Title', '', 'Clean body.', ''].join('\n'))
      writeFileSync(tablePath, ['# Reference', '', '| A | B |', '|---|---|', ''].join('\n'))
      const streamPath = writeStream(dir, [cleanPath, tablePath])

      const results = await lintSkillPathStream(streamPath)

      expect(results).toHaveLength(2)
      expect(results[0]?.violations).toHaveLength(0)
      expect(results[1]?.violations.map((violation) => violation.ruleId)).toEqual(['TABLE-001'])
    })
  })
})
