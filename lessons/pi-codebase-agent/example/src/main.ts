import { sample } from './sample.js';
import { mkdtemp } from 'node:fs/promises';
import { join } from 'node:path';
import { run } from './agent-runner.js';
import { gateway, recorded } from './model.js';
import { reading } from './pi-tools.js';
import { Runtime } from './runtime.js';
import { paths } from './run-context.js';
import { loginSources, sequence } from './scenario.js';

const live = process.argv.includes('--gateway');
const repo = process.argv.slice(2).find((x) => !x.startsWith('--'));
if (live && !repo) throw new Error('使用 Gateway 前请显式指定已授权的目标目录');
const base = paths({ repo });
const folder = await mkdtemp(join(base.project, 'run-'));
const session = reading(
  new Runtime(
    paths({
      ...base,
      repo: repo ? base.repo : await sample(join(folder, 'example')),
      artifacts: join(folder, 'artifacts'),
    }),
  ),
  loginSources,
);
const result = await run(session.task, live ? gateway() : recorded(sequence()), {
  onText: (text) => process.stdout.write(text),
});
console.log('\n', {
  input: repo ? '指定仓库' : '合成样本',
  mode: live ? 'gateway' : '脚本化响应',
  folder,
  runId: result.runId,
  turns: result.turns,
  reason: result.reason,
  read: [...session.read],
  written: [...session.written],
  trace: result.trace,
});
if (result.reason !== 'COMPLETED') process.exitCode = 1;
