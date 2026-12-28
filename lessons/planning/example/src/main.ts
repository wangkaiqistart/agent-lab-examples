import { mkdtemp } from 'node:fs/promises';
import { join } from 'node:path';
import { run } from './agent-runner.js';
import { recorded } from './model.js';
import { planning } from './planning.js';
import { prepare } from './workspace.js';
import { sequence } from './scenario.js';

const folder = await mkdtemp(join(import.meta.dirname, '../run-'));
await prepare(folder);
const { store, task } = planning(folder);
const result = await run(task, recorded(sequence()), { limit: 24 });
console.log('独立练习目录', folder, '轮数', result.turns, '停止原因', result.reason);
console.log('计划 v' + store.version, '代码 r' + store.code);
console.table(store.steps.map(({ id, status, evidenceIds }) => ({ id, status, evidenceIds })));
console.table(
  store.evidence.map(({ stepId, version, callId, exit }) => ({ stepId, version, callId, exit })),
);
for (const message of result.messages) {
  if (message.role === 'user' && String(message.content).startsWith('FINAL_REJECTED'))
    console.log(message.content);
  if (message.role === 'toolResult' && message.isError) console.error(message.content);
}
if (result.reason !== 'COMPLETED') process.exitCode = 1;
