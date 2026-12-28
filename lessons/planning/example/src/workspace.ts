import { spawnSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import type { Action } from './plan-store.js';

const file = 'src/auth/session-policy.ts';
const before = 'export const valid = (now: number, expiry: number) => now <= expiry\n';
const after = before.replace('<=', '<');
const checks = {
  target: [[100, 100, false]],
  boundaries: [
    [99, 100, true],
    [100, 100, false],
    [101, 100, false],
  ],
  regression: [
    [0, 1, true],
    [200, 20, false],
    [1000, 1001, true],
  ],
};

export async function prepare(folder: string) {
  await mkdir(join(folder, 'src/auth'), { recursive: true });
  await mkdir(join(folder, 'artifacts'));
  await writeFile(join(folder, file), before, { flag: 'wx' });
  for (const [scope, inputs] of Object.entries(checks)) {
    const test = [
      'import assert from "node:assert/strict"',
      'import { valid } from "./' + file + '"',
      'for (const [now, expiry, expected] of ' + JSON.stringify(inputs) + ')',
      '  assert.equal(valid(now, expiry), expected)',
    ].join('\n');
    await writeFile(join(folder, scope + '.mjs'), test, { flag: 'wx' });
  }
}

// 只允许修改我们刚生成的比较表达式。模型没有传入代码、路径或命令的入口。
export async function execute(folder: string, action: Action, text?: string) {
  const target = join(folder, file);
  if (action === 'read') return { output: await readFile(target, 'utf8') };
  if (action === 'patch') {
    if ((await readFile(target, 'utf8')) !== before) throw Error('SOURCE_CHANGED');
    await writeFile(target, after);
    return { output: file + '  now <= expiry  →  now < expiry' };
  }
  if (action === 'report') {
    if (!text?.trim() || text.length > 4000) throw Error('INVALID_REPORT');
    const path = 'artifacts/login-fix.md';
    await writeFile(join(folder, path), text, { flag: 'wx' });
    return { output: path };
  }
  const scope = action === 'reproduce' ? 'target' : action;
  if (!Object.hasOwn(checks, scope)) throw Error('UNKNOWN_SCOPE');
  const child = spawnSync(process.execPath, [scope + '.mjs'], {
    cwd: folder,
    encoding: 'utf8',
    timeout: 5000,
    env: { NO_COLOR: '1' },
  });
  if (child.status === 0) return { exit: 0, output: scope + ' passed' };
  if (
    child.status === 1 &&
    child.stderr.includes('AssertionError') &&
    child.stderr.includes('true !== false')
  )
    return { exit: 1, output: 'true !== false at expiry' };
  throw Error('TEST_PROCESS_FAILED');
}
