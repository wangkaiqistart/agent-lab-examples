import { afterEach, beforeEach, expect, it } from 'vitest';
import { mkdtemp, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import {
  fauxAssistantMessage as reply,
  fauxToolCall as call,
} from '@earendil-works/pi-ai/providers/faux';
import { run } from '../src/agent-runner.js';
import { recorded } from '../src/model.js';
import { reading } from '../src/pi-tools.js';
import { Runtime } from '../src/runtime.js';
import { paths } from '../src/run-context.js';
import { loginSources, report, sequence } from '../src/scenario.js';
import { sample } from '../src/sample.js';

let folder: string, session: ReturnType<typeof reading>;
beforeEach(async () => {
  folder = await mkdtemp(join(tmpdir(), 'pi-read-'));
  const repo = await sample(join(folder, 'sample'));
  session = reading(new Runtime(paths({ project: folder, repo })), loginSources);
});
afterEach(async () => {
  await rm(folder, { recursive: true, force: true });
});

it('下一轮确实读到同一编号的搜索结果', async () => {
  let received = false;
  const driver = recorded([
    reply(call('search_code', { query: 'login' }, { id: 'search-A' })),
    (ctx) => {
      const result = ctx.messages.find((m) => m.role === 'toolResult' && m.toolCallId === 'search-A');
      expect(result).toMatchObject({ details: { id: 'search-A', code: 'OK' } });
      received = ctx.messages.some(
        (m) =>
          m.role === 'toolResult' &&
          !m.isError &&
          m.toolCallId === 'search-A' &&
          JSON.stringify(m.content).includes('routes/login.ts'),
      );
      return reply('完成');
    },
  ]);
  const result = await run(session.task, driver, { limit: 2 });
  expect(received).toBe(true);
  expect(result.turns).toBe(2);
  expect(result.reason).toBe('MAX_TURNS_EXCEEDED');
  expect(session.runtime.log[0].id).toBe('search-A');
});

it('提前结束时 Follow-up 指明缺项，同一次运行内补查后才能交付', async () => {
  const outcome = await run(session.task, recorded(sequence()));
  expect(outcome.reason).toBe('COMPLETED');
  expect(outcome.turns).toBe(5);
  expect(
    outcome.messages.filter((m) => m.role === 'user' && String(m.content).includes('FINAL_REJECTED')),
  ).toHaveLength(1);
  expect(session.read).toEqual(new Set(loginSources));
  expect(session.written).toEqual(new Set(['artifacts/login-flow.md']));
  const text = await readFile(join(folder, 'artifacts/login-flow.md'), 'utf8');
  expect(text).toBe(report);
  for (const name of session.read) {
    expect(text).toContain(name);
    expect(await readFile(join(session.runtime.roots.repo, name), 'utf8')).toBeTruthy();
  }
  expect(outcome.trace.filter((e) => e.event === 'tool_execution_end').map((e) => e.id)).toEqual(
    session.runtime.log.map((e) => e.id),
  );
});

it('读够三份文件仍缺数据访问层时，反馈只列出缺少的必读路径', async () => {
  const other = 'src/status.ts';
  await writeFile(join(session.runtime.roots.repo, other), 'export const healthy = true');
  const pathsRead = [loginSources[0], loginSources[1], other];
  const target = 'artifacts/login-flow.md';
  const result = await run(
    session.task,
    recorded([
      reply(pathsRead.map((path, i) => call('read_file', { path }, { id: 'read-' + i }))),
      reply(call('write_file', { path: target, content: report }, { id: 'write' })),
      reply('已完成'),
      reply('仍缺证据'),
    ]),
    { limit: 4 },
  );
  expect(session.read).toEqual(new Set(pathsRead));
  expect(session.written).toEqual(new Set([target]));
  expect(session.task.missing()).toEqual([loginSources[2]]);
  expect(result.reason).toBe('MAX_TURNS_EXCEEDED');
  const feedback = result.messages.find(
    (m) => m.role === 'user' && String(m.content).includes('FINAL_REJECTED'),
  );
  expect(feedback).toMatchObject({ content: expect.stringContaining(loginSources[2]) });
});

it('只收到自然结束消息时，缺项仍然会进入下一轮', async () => {
  let followUp = '';
  const driver = recorded([
    reply('已经做完'),
    (ctx) => {
      followUp = JSON.stringify(ctx.messages.at(-1));
      return reply('未能完成');
    },
  ]);
  await run(session.task, driver, { limit: 2 });
  expect(followUp).toContain('FINAL_REJECTED');
  expect(followUp).toContain('artifacts/login-flow.md');
  expect(followUp).toContain(loginSources[0]);
});

it('调换参数顺序不会绕开第三次重复拦截', async () => {
  const actions = [
    { path: '.', query: 'login' },
    { query: 'login', path: '.' },
    { path: '.', query: 'login' },
  ];
  const result = await run(
    session.task,
    recorded(actions.map((a, i) => reply(call('search_code', a, { id: 'c' + i })))),
  );
  expect(result.reason).toBe('REPEATED_ACTION');
  expect(result.messages.at(-1)).toMatchObject({ role: 'toolResult', isError: true, toolCallId: 'c2' });
  expect(session.runtime.calls.get('search_code')).toBe(2);
});

it('三个不同动作消耗三轮，禁止第四轮', async () => {
  const driver = recorded(['a', 'b', 'c', 'd'].map((query) => reply(call('search_code', { query }))));
  const result = await run(session.task, driver, { limit: 3 });
  expect(result.reason).toBe('MAX_TURNS_EXCEEDED');
  expect(result.turns).toBe(3);
  expect(session.runtime.log).toHaveLength(3);
});

it('取消后不再调用工具', async () => {
  const controller = new AbortController();
  const driver = recorded([reply('一个需要一段时间才能完成的回答'), reply(call('list_files', {}))], 10);
  const result = await run(session.task, driver, {
    signal: controller.signal,
    onText: () => controller.abort(),
  });
  expect(result.reason).toBe('ABORTED');
  expect(session.runtime.log).toHaveLength(0);
});

it('模型报错直接退出', async () => {
  const driver = recorded([reply('无可用响应', { stopReason: 'error', errorMessage: 'deliberate' })]);
  const result = await run(session.task, driver);
  expect(result.reason).toBe('MODEL_ERROR');
});

it('拒绝越界和符号链接，错误回执不能补足证据', async () => {
  const runtime = session.runtime;
  await symlink(folder, join(runtime.roots.repo, 'other'));
  const result = await run(
    session.task,
    recorded([
      reply(call('read_file', { path: 'other/file.ts' }, { id: 'outside' })),
      reply(call('write_file', { path: '../x.md', content: 'x' })),
    ]),
    { limit: 2 },
  );
  expect(result.messages.filter((m) => m.role === 'toolResult' && m.isError)).toHaveLength(2);
  expect(runtime.log.map((r) => r.code)).toEqual(['PATH_DENIED', 'PATH_DENIED']);
  expect(runtime.calls.size).toBe(0);
  expect(session.task.missing()).toHaveLength(4);
});

it('同轮两次读取共用编号，整批不执行', async () => {
  const batch = loginSources.slice(0, 2).map((path) => call('read_file', { path }, { id: 'a' }));
  const result = await run(session.task, recorded([reply(batch), reply('完成')]), { limit: 2 });
  expect(result.reason).toBe('MODEL_ERROR');
  expect(result.turns).toBe(1);
  expect(session.runtime.log).toHaveLength(0);
  expect(result.messages.filter((m) => m.role === 'toolResult' && !m.isError)).toHaveLength(0);
});

it('编号在整个 Run 内不能重复，后一个批次也不能先执行有效项', async () => {
  const read = (id: string, i: number) => call('read_file', { path: loginSources[i] }, { id });
  const model = recorded([reply(read('a', 0)), reply([read('b', 1), read('a', 2)])]);
  const result = await run(session.task, model, { limit: 2 });
  expect(result.reason).toBe('MODEL_ERROR');
  expect(session.runtime.log.map((item) => item.id)).toEqual(['a']);
});
