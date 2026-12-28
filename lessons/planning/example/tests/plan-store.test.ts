import { test, expect } from 'vitest';
import { PlanStore, step } from '../src/plan-store.js';
import { initial, revision } from '../src/scenario.js';

function base() {
  const s = new PlanStore();
  s.create(initial());
  return s;
}
function known() {
  const s = base();
  s.start('inspect');
  const id = s.record({ stepId: 'inspect', action: 'read', output: 'now <= expiry', callId: 'c1' });
  s.complete('inspect', [id]);
  s.start('reproduce');
  const failed = s.record({
    stepId: 'reproduce',
    action: 'reproduce',
    exit: 1,
    output: 'true !== false',
    callId: 'c2',
  });
  s.complete('reproduce', [failed]);
  return { s, change: revision(1, '到期判断错误', [failed]) };
}

test('只允许启动依赖已完成的步骤', () => {
  const s = base();
  expect(s.readySteps()).toEqual(['inspect']);
  expect(() => s.start('reproduce')).toThrow('PLAN_STEP_NOT_READY');
  s.start('inspect');
  s.fail('inspect');
  expect(s.readySteps()).toEqual([]);
});
test('有下游的步骤不能直接跳过', () => {
  const s = base();
  expect(() => s.skip('inspect')).toThrow('PLAN_SKIP_REQUIRES_REWIRE');
  expect(s.readySteps()).toEqual(['inspect']);
});
test('完成需要证据', () => {
  const s = base();
  s.start('inspect');
  expect(() => s.complete('inspect', [])).toThrow('PLAN_COMPLETION_REQUIRES_EVIDENCE');
});
test('拒绝杜撰的证据', () => {
  const s = base();
  s.start('inspect');
  expect(() => s.complete('inspect', ['abc'])).toThrow('PLAN_UNKNOWN_EVIDENCE');
});
test('证据只能归属原步骤', () => {
  const { s } = known();
  s.start('modifyPasswordLogic');
  expect(() => s.complete('modifyPasswordLogic', ['ev-1'])).toThrow('PLAN_EVIDENCE_STEP_MISMATCH');
});
test('错误的断言失败不能证明已复现', () => {
  const s = new PlanStore();
  s.create([step('x', 'reproduce')]);
  s.start('x');
  const id = s.record({
    stepId: 'x',
    action: 'reproduce',
    exit: 1,
    output: 'other failure',
    callId: 'c3',
  });
  expect(() => s.complete('x', [id])).toThrow('PLAN_COMPLETION_REJECTED');
  expect(s.get('x').status).toBe('in_progress');
});
test('同版重测失败后不能挑旧的通过证据', () => {
  const s = new PlanStore();
  s.create([step('test', 'target')]);
  s.start('test');
  function record(callId: string, exit: number) {
    return s.record({ stepId: 'test', action: 'target', exit, output: String(exit), callId });
  }
  const old = record('first', 0);
  const failed = record('second', 1);
  expect(() => s.complete('test', [old])).toThrow('PLAN_EVIDENCE_SUPERSEDED');
  expect(() => s.complete('test', [failed])).toThrow('PLAN_COMPLETION_REJECTED');
  expect(s.get('test').status).toBe('in_progress');
  const latest = record('third', 0);
  s.complete('test', [latest]);
  expect(s.get('test').evidenceIds).toEqual([latest]);
});
test('补丁之后的验收不能复用旧版本', () => {
  const s = new PlanStore();
  s.create([step('test', 'target'), step('fix', 'patch')]);
  s.start('test');
  s.start('fix');
  const old = s.record({ stepId: 'test', action: 'target', exit: 0, output: 'passed', callId: 'c1' });
  s.record({ stepId: 'fix', action: 'patch', output: 'diff', callId: 'c2' });
  expect(() => s.complete('test', [old])).toThrow('PLAN_EVIDENCE_STALE');
});
test('只变计划版本，保留修订和改接记录', () => {
  const { s, change } = known();
  s.revise(change);
  expect(s.version).toBe(2);
  expect(s.code).toBe(0);
  expect(s.get('modifyPasswordLogic').status).toBe('skipped');
  expect(s.get('verify_target').dependsOn).toEqual(['fixExpiryCheck']);
  expect(s.get('verify_regression').dependsOn).toEqual(['verify_target', 'verify_boundaries']);
  expect(s.revisions[0].changes).toContain('rewire:verify_target');
});
test('依赖环使整个修订回滚', () => {
  const { s, change } = known();
  const prior = s.snapshot();
  change.next.dependsOn = ['verify_regression'];
  expect(() => s.revise(change)).toThrow('PLAN_DEPENDENCY_CYCLE');
  expect(s.snapshot()).toBe(prior);
  expect(s.revisions).toEqual([]);
});
test('修订必须有理由和证据', () => {
  const { s, change } = known();
  expect(() => s.revise({ ...change, reason: '' })).toThrow('PLAN_REVISION_REQUIRES_REASON');
  expect(() => s.revise({ ...change, evidenceIds: [] })).toThrow('PLAN_REVISION_REQUIRES_EVIDENCE');
});
test('拒绝旧版本的修订', () => {
  const { s, change } = known();
  expect(() => s.revise({ ...change, expectedVersion: 0 })).toThrow('PLAN_VERSION_CONFLICT');
  expect(s.version).toBe(1);
});
test('限制修订次数', () => {
  const { s, change } = known();
  s.revise(change);
  expect(() => s.revise({ ...change, expectedVersion: 2 })).toThrow('PLAN_MAX_REVISIONS_EXCEEDED');
  expect(s.version).toBe(2);
});
test('拒绝未知依赖和重复编号', () => {
  const s = new PlanStore();
  expect(() => s.create([step('x', 'read', 'y')])).toThrow('PLAN_UNKNOWN_DEPENDENCY');
  expect(() => s.create([step('x', 'read'), step('x', 'patch')])).toThrow('PLAN_DUPLICATE_STEP');
  expect(s.version).toBe(0);
});
