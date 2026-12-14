import { describe, expect, test } from 'bun:test'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

function withTempDir(fn: (dir: string) => void): void {
  const dir = mkdtempSync(join(tmpdir(), 'lint-md-cli-test-'))
  try {
    fn(dir)
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
}

function writeStream(dir: string, paths: string[]): string {
  const streamPath = join(dir, 'selected-paths.bin')
  writeFileSync(streamPath, Buffer.from(paths.map((path) => `${path}\0`).join(''), 'utf8'))
  return streamPath
}

const cliPath = join(import.meta.dir, '../src/cli/lint-md.ts')
const scriptsNodeDir = join(import.meta.dir, '..')
const fixturesDir = join(import.meta.dir, 'fixtures', 'proposal-workspaces')
const displayTasksSkillPath = join(import.meta.dir, '../../../skills/display-tasks/SKILL.md')

describe('lint-md CLI', () => {
  test('valid markdown file exits 0 with no stderr output', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'valid.md')
      writeFileSync(filePath, '# Valid Heading\n\nSome content.\n')

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--', filePath], {
        env: { ...process.env },
      })

      expect(result.exitCode).toBe(0)
      expect(result.stderr.toString()).toBe('')
    })
  })

  test('file with violations exits 1 with violations on stderr', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'violations.md')
      writeFileSync(filePath, '# Duplicate\n\nContent\n\n# Duplicate\n')

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--', filePath], {
        env: { ...process.env },
      })

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).not.toBe('')
      expect(result.stderr.toString()).toContain('duplicate')
    })
  })

  test('nonexistent path exits 3 with error message', () => {
    const result = Bun.spawnSync(
      ['bun', 'run', cliPath, '--', '/nonexistent/path/file.md'],
      { env: { ...process.env } },
    )

    expect(result.exitCode).toBe(3)
    expect(result.stderr.toString()).toContain('path not found')
  })

  test('no arguments exits 1 with usage error from cleye', () => {
    const result = Bun.spawnSync(['bun', 'run', cliPath], {
      env: { ...process.env },
    })

    expect(result.exitCode).toBe(1)
    expect(result.stderr.toString()).toContain('Missing required parameter')
  })

  test('valid proposal workspace exits 0', () => {
    const result = Bun.spawnSync(
      ['bun', 'run', cliPath, '--', join(fixturesDir, 'valid-short')],
      { env: { ...process.env } },
    )

    expect(result.exitCode).toBe(0)
    expect(result.stderr.toString()).toBe('')
  })

  test('valid complex proposal workspace exits 0', () => {
    const result = Bun.spawnSync(
      ['bun', 'run', cliPath, '--', join(fixturesDir, 'valid-complex')],
      { env: { ...process.env } },
    )

    expect(result.exitCode).toBe(0)
    expect(result.stderr.toString()).toBe('')
  })

  test('proposal workspace with violations exits 1', () => {
    const result = Bun.spawnSync(
      ['bun', 'run', cliPath, '--', join(fixturesDir, 'missing-heading')],
      { env: { ...process.env } },
    )

    expect(result.exitCode).toBe(1)
    expect(result.stderr.toString()).toContain('Missing required H2 heading')
  })

  test('proposal workspace reports aggregated diagnostics on stderr', () => {
    const result = Bun.spawnSync(
      ['bun', 'run', cliPath, '--', join(fixturesDir, 'invalid-toc')],
      { env: { ...process.env } },
    )

    expect(result.exitCode).toBe(1)
    const stderr = result.stderr.toString()
    expect(stderr).toContain('TOC')
  })

  test('generic file rejects tables', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'with-table.md')
      writeFileSync(
        filePath,
        '# Heading\n\n| A | B |\n|---|---|\n| 1 | 2 |\n',
      )

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--', filePath], {
        env: { ...process.env },
      })

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).toContain('no-tables')
    })
  })

  test('canonical display-tasks fenced table example passes ordinary lint', () => {
    const source = readFileSync(displayTasksSkillPath, 'utf8')
    expect(source).toContain(
      [
        '```markdown',
        '| Task | Purpose | Depends on | Starting files | Suggested outputs | Skills |',
        '| ---- | ------- | ---------- | -------------- | ----------------- | ------ |',
        '```',
      ].join('\n'),
    )

    const result = Bun.spawnSync(['bun', 'run', cliPath, '--', displayTasksSkillPath], {
      env: { ...process.env },
    })

    expect(result.exitCode).toBe(0)
    expect(result.stderr.toString()).toBe('')
  })

  test('lookalike display-tasks file with an extra table fails ordinary lint', () => {
    withTempDir((dir) => {
      const lookalikeDir = join(dir, 'skills', 'display-tasks')
      const filePath = join(lookalikeDir, 'SKILL.md')
      mkdirSync(lookalikeDir, { recursive: true })
      writeFileSync(
        filePath,
        [
          '# Display Tasks',
          '',
          '## Output Format',
          '',
          '```markdown',
          '| Purpose | Starting files | Suggested outputs | Skills |',
          '| ------- | -------------- | ----------------- | ------ |',
          '```',
          '',
          '## Additional Content',
          '',
          '| Extra | Table |',
          '| ----- | ----- |',
          '| value | value |',
          '',
          '# Display Tasks',
        ].join('\n'),
      )

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--', filePath], {
        env: { ...process.env },
      })

      const stderr = result.stderr.toString()
      expect(result.exitCode).toBe(1)
      expect(stderr).toContain('no-tables')
      expect(stderr).toContain('no-duplicate-headings')
    })
  })

  test('proposal workspace rejects tables with a no-tables violation', () => {
    withTempDir((dir) => {
      const proposalPath = join(dir, 'PROPOSAL.md')
      const sourcePath = join(dir, 'src.md')
      writeFileSync(
        proposalPath,
        [
          '---',
          'title: Tables Allowed',
          'slug: tables-allowed',
          'created: 2025-01-01',
          'created-at: 2025-01-01T00:00:00Z',
          'status: draft',
          'readiness: not-ready',
          'decision-owner: tester',
          'source-documents:',
          '  - src.md',
          '---',
          '',
          '## Table of Contents',
          '',
          '- [Recommendation](#recommendation)',
          '- [Technical Rationale](#technical-rationale)',
          '- [Questions](#questions)',
          '- [Options Considered](#options-considered)',
          '- [Implementation Details](#implementation-details)',
          '- [Verification Criteria](#verification-criteria)',
          '- [Sources](#sources)',
          '',
          '## Recommendation',
          '',
          '| Col A | Col B |',
          '|-------|-------|',
          '| a     | b     |',
          '',
          '## Technical Rationale',
          '',
          'Tables are fine in proposals.',
          '',
          '## Questions',
          '',
          'None.',
          '',
          '## Options Considered',
          '',
          'One option.',
          '',
          '## Implementation Details',
          '',
          'Simple.',
          '',
          '## Verification Criteria',
          '',
          'Passes.',
          '',
          '## Sources',
          '',
          '- [Source](src.md)',
        ].join('\n'),
      )
      writeFileSync(sourcePath, '# Source')

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--', dir], {
        env: { ...process.env } },
      )

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).toContain('no-tables')
    })
  })
})

describe('lint-md CLI skill profile', () => {
  test('reads the selected path list and reports only skill diagnostics', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(
        filePath,
        ['# Duplicate', '', '| A | B |', '|---|---|', '', '# Duplicate', ''].join('\n'),
      )
      const streamPath = writeStream(dir, [filePath])

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--paths-from', streamPath], {
        env: { ...process.env },
      })

      const stderr = result.stderr.toString()
      expect(result.exitCode).toBe(1)
      expect(stderr).toContain('TABLE-001')
      expect(stderr).not.toContain('no-tables')
      expect(stderr).not.toContain('duplicate')
    })
  })

  test('a clean selected path list exits 0', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['# Title', '', 'Clean body.', ''].join('\n'))
      const streamPath = writeStream(dir, [filePath])

      const result = Bun.spawnSync(
        ['bun', 'run', cliPath, '--profile', 'skill', '--paths-from', streamPath],
        { env: { ...process.env } },
      )

      expect(result.exitCode).toBe(0)
      expect(result.stderr.toString()).toBe('')
    })
  })

  test('a malformed nonempty stream exits 3 before lint', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['# Title', '', '| A | B |', '|---|---|', ''].join('\n'))
      const streamPath = join(dir, 'malformed.bin')
      writeFileSync(streamPath, Buffer.from(`${filePath}\0partial`, 'utf8'))

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--paths-from', streamPath], {
        env: { ...process.env },
      })

      expect(result.exitCode).toBe(3)
      expect(result.stderr.toString()).toContain('malformed')
      expect(result.stderr.toString()).not.toContain('TABLE-001')
    })
  })

  test('an empty stream exits 3', () => {
    withTempDir((dir) => {
      const streamPath = join(dir, 'empty.bin')
      writeFileSync(streamPath, Buffer.alloc(0))

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--paths-from', streamPath], {
        env: { ...process.env },
      })

      expect(result.exitCode).toBe(3)
      expect(result.stderr.toString()).toContain('empty')
    })
  })

  test('invalid UTF-8 in the stream exits 3 before lint', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['# Title', '', '| A | B |', '|---|---|', ''].join('\n'))
      const streamPath = join(dir, 'invalid-utf8.bin')
      writeFileSync(
        streamPath,
        Buffer.concat([Buffer.from(filePath, 'utf8'), Buffer.from([0xff, 0])]),
      )

      const result = Bun.spawnSync(['bun', 'run', cliPath, '--paths-from', streamPath], {
        env: { ...process.env },
      })

      expect(result.exitCode).toBe(3)
      expect(result.stderr.toString()).toContain('invalid UTF-8')
      expect(result.stderr.toString()).not.toContain('TABLE-001')
    })
  })

  test('an end-of-flags positional filename is not reinterpreted as a flag', () => {
    withTempDir((dir) => {
      const filePath = join(dir, '--flagged.md')
      writeFileSync(filePath, ['# Title', '', 'Clean body.', ''].join('\n'))

      const result = Bun.spawnSync(
        ['bun', 'run', cliPath, '--', '--', '--flagged.md'],
        { cwd: dir, env: { ...process.env } },
      )

      expect(result.exitCode).toBe(0)
      expect(result.stderr.toString()).toBe('')
    })
  })

  test('the package script no longer swallows real flags', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'SKILL.md')
      writeFileSync(filePath, ['# Title', '', '| A | B |', '|---|---|', ''].join('\n'))
      const streamPath = writeStream(dir, [filePath])

      const result = Bun.spawnSync(
        ['bun', 'run', 'lint:md', '--paths-from', streamPath],
        { cwd: scriptsNodeDir, env: { ...process.env } },
      )

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).toContain('TABLE-001')
    })
  })

  test('the package script still lints a generic file', () => {
    withTempDir((dir) => {
      const filePath = join(dir, 'generic.md')
      writeFileSync(filePath, ['# Duplicate', '', 'Content', '', '# Duplicate', ''].join('\n'))

      const result = Bun.spawnSync(
        ['bun', 'run', 'lint:md', '--', filePath],
        { cwd: scriptsNodeDir, env: { ...process.env } },
      )

      expect(result.exitCode).toBe(1)
      expect(result.stderr.toString()).toContain('no-duplicate-headings')
    })
  })
})
