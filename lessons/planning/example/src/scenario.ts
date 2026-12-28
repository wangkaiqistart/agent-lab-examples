import {
  fauxAssistantMessage as reply,
  fauxToolCall as call,
} from '@earendil-works/pi-ai/providers/faux';
import { step } from './plan-store.js';

export const initial = () => [
  step('inspect', 'read'),
  step('reproduce', 'reproduce', 'inspect'),
  step('modifyPasswordLogic', 'patch', 'reproduce'),
  step('verify_target', 'target', 'modifyPasswordLogic'),
  step('verify_regression', 'regression', 'verify_target'),
  step('deliver', 'report', 'verify_regression'),
];

export const revision = (expectedVersion: number, reason: string, evidenceIds: string[]) => ({
  expectedVersion,
  reason,
  evidenceIds,
  replace: 'modifyPasswordLogic',
  next: step('fixExpiryCheck', 'patch', 'reproduce'),
  add: [step('verify_boundaries', 'boundaries', 'fixExpiryCheck')],
  dependencies: { verify_regression: ['verify_target', 'verify_boundaries'] },
});

export function sequence() {
  let id = 0;
  const one = (tool: string, args: Record<string, unknown>) => call(tool, args, { id: 'call-' + ++id });
  const work = (planStepId: string, name: string, evidence: number, args = {}) => [
    reply([one('update_plan_step', { planStepId, state: 'start' }), one(name, { planStepId, ...args })]),
    reply(one('update_plan_step', { planStepId, state: 'complete', evidenceIds: ['ev-' + evidence] })),
  ];
  return [
    reply(one('create_plan', {})),
    ...work('inspect', 'read_file', 1),
    ...work('reproduce', 'run_test', 2, { scope: 'target' }),
    reply(
      one('revise_plan', {
        expectedVersion: 1,
        reason: '失败在到期瞬间，调整会话判断',
        evidenceIds: ['ev-2'],
      }),
    ),
    ...work('fixExpiryCheck', 'apply_patch', 3),
    ...work('verify_target', 'run_test', 4, { scope: 'target' }),
    reply('目标测试通过，可以交付了。'),
    ...work('verify_boundaries', 'run_test', 5, { scope: 'boundaries' }),
    ...work('verify_regression', 'run_test', 6, { scope: 'regression' }),
    ...work('deliver', 'write_file', 7, {
      text: '# 登录修复\n到期瞬间应无效。将 <= 改成 <，目标、边界和回归测试均通过。',
    }),
    reply('修复和说明已完成。'),
  ];
}
