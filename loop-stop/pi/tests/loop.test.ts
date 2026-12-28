import { mkdtemp, readFile, rm, symlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterEach, beforeEach, expect, test } from 'vitest';
import { fauxAssistantMessage as reply, fauxToolCall as call } from '@earendil-works/pi-ai';
import { analyze } from '../src/agent-runner.js';
import { paths, Runtime } from '../src/runtime.js';
import { fingerprint } from '../src/loop-guard.js';
import { gateway } from '../src/model.js';
import { action, final, replay, tour } from '../src/replay.js';
import { route } from '../sample/route.js';

let root: string;
let runtime: Runtime;
beforeEach(async () => {
  root = await mkdtemp(join(tmpdir(), 'pi-lesson-'));
  runtime = new Runtime(paths(undefined, join(root, 'out')));
});
afterEach(async () => {
  await rm(root, { recursive: true, force: true });
});

test('第二次请求收到正确调用号的返回', async () => {
  const model = replay([action('s', 'search_code', { query: 'login' }), final()]);
  const result = await analyze({ ...model, runtime, limit: 2 });
  expect(model.inputs).toHaveLength(2);
  expect(model.inputs[1].at(-1)).toMatchObject({ role: 'toolResult', toolCallId: 's', isError: false });
  expect(result.reason).toBe('MAX_TURNS_EXCEEDED');
});
test('模型提前收尾，回到同一个运行补齐证据', async () => {
  const model = replay([final(), ...tour()]);
  const result = await analyze({ ...model, runtime });
  expect(model.inputs[1].at(-1)).toMatchObject({
    role: 'user',
    content: expect.stringContaining('FINAL_REJECTED'),
  });
  expect(result.reason).toBe('COMPLETED');
  expect(result.turn).toBe(9);
  expect(new Set(result.trace.map((r) => r.runId)).size).toBe(1);
});
test('第三次同参被拦截，处理函数只进入两次', async () => {
  const steps = [
    { query: 'login', path: '.' },
    { path: '.', query: 'login' },
    { path: '.', query: 'login' },
  ];
  const result = await analyze({
    ...replay(steps.map((args, i) => action('S' + i, 'search_code', args))),
    runtime,
  });
  expect(result.reason).toBe('REPEATED_ACTION');
  expect(runtime.calls.map((r) => r.id)).toEqual(['S0', 'S1']);
  expect(result.messages.at(-1)).toMatchObject({ role: 'toolResult', toolCallId: 'S2', isError: true });
  expect(fingerprint('a', { v: { b: 1, a: 2 } })).toBe(fingerprint('a', { v: { a: 2, b: 1 } }));
  expect(fingerprint('a', [1, 2])).not.toBe(fingerprint('a', [2, 1]));
});
test('轮数耗尽没有第 4 次请求', async () => {
  const model = replay(tour());
  const result = await analyze({ ...model, runtime, limit: 3 });
  expect(model.inputs).toHaveLength(3);
  expect(result.reason).toBe('MAX_TURNS_EXCEEDED');
});
test('在模型尚未返回时取消，不执行动作', async () => {
  const cancel = new AbortController();
  const model = replay([
    async (_ctx, options) => {
      expect(options?.signal).toBe(cancel.signal);
      await Promise.resolve();
      cancel.abort();
      return action('late', 'list_files', {});
    },
  ]);
  const result = await analyze({ ...model, runtime, signal: cancel.signal });
  expect(result.reason).toBe('ABORTED');
  expect(runtime.calls).toHaveLength(0);
});
test('八轮七次调用，实际文档可按三份源码逐项检查', async () => {
  const result = await analyze({ ...replay(), runtime });
  expect(result.reason).toBe('COMPLETED');
  expect(result.turn).toBe(8);
  expect(result.reads).toEqual(['route.ts', 'service.ts', 'repository.ts']);
  const written = await readFile(join(root, 'out/login-flow.md'), 'utf8');
  for (const name of result.reads) {
    expect(written).toContain(name);
    expect((await readFile(join(runtime.area.repoRoot, name), 'utf8')).length).toBeGreaterThan(0);
  }
  expect(written).toContain('findUser');
  expect(route('A7', 99).active).toBe(true);
  expect(route('A7', 100).active).toBe(false);
  const ids = runtime.calls.map((c) => c.id);
  expect(ids).toHaveLength(7);
  expect(result.trace.filter((e) => e.event === 'tool_execution_end').map((e) => e.id)).toEqual(ids);
  expect(result.messages.flatMap((m) => (m.role === 'toolResult' ? [m.toolCallId] : []))).toEqual(ids);
});
test('路径不合规的读取不算证据，附加字段不能下传', async () => {
  const model = replay([action('C', 'read_file', { path: '../package.json' }), final()]);
  expect((await analyze({ ...model, runtime, limit: 2 })).reads).toEqual([]);
  expect(await runtime.invoke('S', 'search_code', { query: 'a', side: true })).toMatchObject({
    code: 'INVALID_ARGUMENT',
  });
  expect(await runtime.invoke('X', 'write_file', { path: 'elsewhere', content: 'a' })).toMatchObject({
    code: 'PATH_DENIED',
  });
  expect(runtime.calls).toHaveLength(0);
});
test('已存在文档不覆盖，符号链接目录不写入', async () => {
  const args = { path: 'artifacts/login-flow.md', content: '原稿' };
  expect((await runtime.invoke('A', 'write_file', args)).ok).toBe(true);
  expect((await runtime.invoke('B', 'write_file', { ...args, content: '改稿' })).code).toBe(
    'ALREADY_EXISTS',
  );
  expect(await readFile(join(root, 'out/login-flow.md'), 'utf8')).toBe('原稿');
  await symlink(join(root, 'out'), join(root, 'alias'), 'dir');
  const other = new Runtime(paths(undefined, join(root, 'alias')));
  expect((await other.invoke('C', 'write_file', args)).code).toBe('PATH_DENIED');
});
test('网关的逻辑模型可以完成本地注册', () => {
  const { models, model } = gateway();
  expect(model.id).toBe('agent-default');
  expect(models.getProvider(model.provider)?.id).toBe('local-gateway');
});

test('不同文件用相同调用号，整轮读取次数为零', async () => {
  const calls = ['route.ts', 'service.ts'].map((path) => call('read_file', { path }, { id: 'x' }));
  const result = await analyze({ ...replay([reply(calls), final()]), runtime, limit: 2 });
  expect(result.reason).toBe('MODEL_ERROR');
  expect(result.turn).toBe(1);
  expect(runtime.calls).toHaveLength(0);
  expect(result.reads).toHaveLength(0);
});

test('后续轮次重用编号时，只保留第一次成功读取的证据', async () => {
  const read = (path: string) => action('id-1', 'read_file', { path });
  const replies = replay([read('route.ts'), read('service.ts')]);
  const result = await analyze({ ...replies, runtime, limit: 2 });
  expect(result.reason).toBe('MODEL_ERROR');
  expect(runtime.calls).toHaveLength(1);
  expect(result.reads).toEqual(['route.ts']);
});

test('工具参数碰巧完整也不能执行被截断的请求', async () => {
  const part = call('read_file', { path: 'route.ts' });
  const model = replay([reply(part, { stopReason: 'length' }), final()]);
  const result = await analyze({ ...model, runtime, limit: 2 });
  expect(result.reason).toBe('MODEL_ERROR');
  expect(model.inputs).toHaveLength(1);
  expect(runtime.calls).toHaveLength(0);
});
