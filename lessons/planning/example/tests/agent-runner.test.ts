import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { beforeEach, afterEach, test, expect } from 'vitest';
import {
  fauxAssistantMessage as reply,
  fauxToolCall as call,
} from '@earendil-works/pi-ai/providers/faux';
import { run } from '../src/agent-runner.js';
import { recorded } from '../src/model.js';
import { planning } from '../src/planning.js';
import { prepare } from '../src/workspace.js';
import { sequence } from '../src/scenario.js';

let folder: string, session: ReturnType<typeof planning>;
beforeEach(async () => {
  folder = await mkdtemp(join(tmpdir(), 'pi-fix-'));
  await prepare(folder);
  session = planning(folder);
});
afterEach(async () => {
  await rm(folder, { force: true, recursive: true });
});

test('完整修订、补丁、三组测试、拒绝提前完成和报告', async () => {
  const { task, store, calls } = session;
  const driver = recorded(sequence());
  const prompts: string[] = [];
  const result = await run(
    task,
    {
      ...driver,
      stream: (model, ctx, options) => {
        prompts.push(ctx.systemPrompt || '');
        return driver.stream(model, ctx, options);
      },
    },
    { limit: 24 },
  );
  expect(prompts[0]).toContain('尚未创建计划');
  expect(prompts.at(-1)).toContain('"version":2');
  expect(prompts.at(-1)).not.toContain('"version":1,"code":0');
  expect(result.reason).toBe('COMPLETED');
  expect(result.turns).toBe(18);
  expect(store.version).toBe(2);
  expect(store.get('modifyPasswordLogic').status).toBe('skipped');
  expect(store.get('verify_regression').dependsOn).toEqual(['verify_target', 'verify_boundaries']);
  expect(
    store.evidence.filter((e) => e.exit !== undefined).map((e) => [e.action, e.exit, e.version]),
  ).toEqual([
    ['reproduce', 1, 0],
    ['target', 0, 1],
    ['boundaries', 0, 1],
    ['regression', 0, 1],
  ]);
  expect(calls.get('apply_patch')).toBe(1);
  expect(calls.get('run_test')).toBe(4);
  expect(
    result.messages.some((m) => m.role === 'user' && String(m.content).includes('FINAL_REJECTED')),
  ).toBe(true);
  expect(await readFile(join(folder, 'src/auth/session-policy.ts'), 'utf8')).toContain('now < expiry');
  expect(await readFile(join(folder, 'artifacts/login-fix.md'), 'utf8')).toContain('回归测试均通过');
});

test('缺步骤编号，修改处理函数调用零次', async () => {
  const result = await run(
    session.task,
    recorded([reply(call('create_plan', {})), reply(call('apply_patch', {}))]),
    { limit: 2 },
  );
  expect(JSON.stringify(result.messages.at(-1))).toContain('PLAN_STEP_REQUIRED');
  expect(session.calls.get('apply_patch') ?? 0).toBe(0);
});
test('未就绪步骤，测试进程启动零次', async () => {
  const result = await run(
    session.task,
    recorded([
      reply(call('create_plan', {})),
      reply(call('run_test', { planStepId: 'reproduce', scope: 'target' })),
    ]),
    { limit: 2 },
  );
  expect(JSON.stringify(result.messages.at(-1))).toContain('PLAN_STEP_NOT_READY');
  expect(session.calls.get('run_test') ?? 0).toBe(0);
});
test('引用不存在的证据，步骤仍在执行中', async () => {
  const result = await run(
    session.task,
    recorded([
      reply(call('create_plan', {})),
      reply(call('update_plan_step', { planStepId: 'inspect', state: 'start' })),
      reply(
        call('update_plan_step', { planStepId: 'inspect', state: 'complete', evidenceIds: ['ev-99'] }),
      ),
    ]),
    { limit: 3 },
  );
  expect(JSON.stringify(result.messages.at(-1))).toContain('PLAN_UNKNOWN_EVIDENCE');
  expect(session.store.get('inspect').status).toBe('in_progress');
});
test('没有交付证据时先补充任务，预算用完后停止', async () => {
  const result = await run(session.task, recorded([reply('好了'), reply('好了')]), { limit: 2 });
  expect(result.reason).toBe('MAX_TURNS_EXCEEDED');
  expect(
    result.messages.some((m) => m.role === 'user' && String(m.content).includes('FINAL_REJECTED')),
  ).toBe(true);
  expect(session.store.evidence).toHaveLength(0);
});

test('编号无效时不能创建计划', async () => {
  for (const ids of [['c', 'c'], ['  ']]) {
    const batch = ids.map((id) => call('create_plan', {}, { id }));
    const result = await run(session.task, recorded([reply(batch)]), { limit: 1 });
    expect(result.reason).toBe('MODEL_ERROR');
    expect(session.calls.get('create_plan') ?? 0).toBe(0);
    expect(session.store.version).toBe(0);
  }
});
