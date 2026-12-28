import { Type } from 'typebox';
import type { AgentTool } from '@earendil-works/pi-agent-core';
import type { Task } from './agent-runner.js';
import { PlanStore, type Evidence } from './plan-store.js';
import { initial, revision } from './scenario.js';
import { execute } from './workspace.js';

const id = Type.String({ minLength: 1 });
const planStepId = Type.Optional(id);
const refs = Type.Array(id);
const schemas = {
  create_plan: {},
  get_plan: {},
  revise_plan: { expectedVersion: Type.Integer(), reason: id, evidenceIds: refs },
  update_plan_step: { planStepId: id, state: id, evidenceIds: Type.Optional(refs) },
  read_file: { planStepId },
  apply_patch: { planStepId },
  run_test: { planStepId, scope: id },
  write_file: { planStepId, text: id },
};
type Input = {
  planStepId?: string;
  state?: string;
  evidenceIds?: string[];
  expectedVersion?: number;
  reason?: string;
  scope?: string;
  text?: string;
};
type Draft = Omit<Evidence, 'callId' | 'version' | 'id'>;

export function planning(folder: string) {
  const store = new PlanStore();
  const calls = new Map<string, number>();
  const planningTools = new Set(['create_plan', 'get_plan', 'revise_plan', 'update_plan_step']);
  const observed = new Set<string>();

  function allow(name: string, raw: unknown) {
    if (planningTools.has(name)) return;
    const { planStepId, scope } = raw as Input;
    if (!planStepId) return name === 'read_file' ? undefined : 'PLAN_STEP_REQUIRED';
    const s = store.steps.find((step) => step.id === planStepId);
    if (!s || s.status !== 'in_progress') return 'PLAN_STEP_NOT_READY';
    if (
      name === 'run_test' &&
      ['target', 'boundaries', 'regression'].includes(scope ?? '') &&
      (s.check === scope || (s.check === 'reproduce' && scope === 'target'))
    )
      return;
    if (name === 'read_file' && s.check === 'read') return;
    if (name === 'apply_patch' && s.id === 'fixExpiryCheck' && s.check === 'patch') return;
    if (name === 'write_file' && s.check === 'report') return;
    return 'PLAN_ACTION_NOT_ALLOWED';
  }

  function update(name: string, input: Input) {
    const id = input.planStepId ?? '',
      evidence = input.evidenceIds ?? [];
    if (name === 'create_plan') store.create(initial());
    if (name === 'revise_plan') {
      if (
        !evidence.some((ref) => store.lookup(ref).action === 'reproduce' && store.lookup(ref).exit === 1)
      )
        throw Error('MISSING_REPRODUCTION');
      store.revise(revision(input.expectedVersion!, input.reason!, evidence));
    }
    if (name === 'update_plan_step') {
      switch (input.state) {
        case 'start':
          store.start(id);
          break;
        case 'complete':
          store.complete(id, evidence);
          break;
        case 'fail':
          store.fail(id);
          break;
        case 'block':
          store.block(id);
          break;
        default:
          throw Error('INVALID_STATE');
      }
    }
    return store.snapshot();
  }

  const tools: AgentTool[] = Object.entries(schemas).map(([name, shape]) => ({
    name,
    description: name,
    label: name,
    parameters: Type.Object(shape, { additionalProperties: false }),
    execute: async (callId, params, signal) => {
      signal?.throwIfAborted();
      if (observed.has(callId)) throw Error('DUPLICATE_CALL');
      observed.add(callId);
      const args = params as Input;
      if (planningTools.has(name))
        return { content: [{ type: 'text', text: update(name, args) }], details: undefined };
      const denied = allow(name, args);
      if (denied) throw Error(denied);
      const stepId = args.planStepId;
      const action = stepId ? store.active(stepId).check : 'read';
      calls.set(name, (calls.get(name) || 0) + 1);
      const outcome = await execute(folder, action, args.text);
      const draft = stepId ? { stepId, action, ...outcome } : undefined;
      return { content: [{ type: 'text', text: JSON.stringify(outcome) }], details: draft };
    },
  }));
  const task: Task = {
    goal: '复现并修正到期边界，验证目标、边界和回归用例，写修复报告。',
    prompt: () => '先创建计划。动作须绑定进行中的步骤。完成时只能引用工具证据。\n' + store.snapshot(),
    tools,
    allow,
    missing: () => store.missing(),
    observe(callId, _tool, draft) {
      if (draft) store.record({ ...(draft as Draft), callId });
    },
  };
  return { task, calls, store };
}
