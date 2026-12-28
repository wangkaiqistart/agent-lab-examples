type Status = 'pending' | 'in_progress' | 'completed' | 'failed' | 'blocked' | 'skipped';
export type Action = 'read' | 'reproduce' | 'patch' | 'target' | 'boundaries' | 'regression' | 'report';
export type Step = {
  id: string;
  dependsOn: string[];
  check: Action;
  status: Status;
  evidenceIds: string[];
};
export type Evidence = {
  id: string;
  stepId: string;
  callId: string;
  action: Action;
  version: number;
  output: string;
  exit?: number;
};
type Change = {
  expectedVersion: number;
  reason: string;
  evidenceIds: string[];
  replace: string;
  next: Step;
  add: Step[];
  dependencies: Record<string, string[]>;
};
export const step = (id: string, check: Action, ...dependsOn: string[]): Step => ({
  id,
  check,
  dependsOn,
  status: 'pending',
  evidenceIds: [],
});

function validate(steps: Step[]) {
  const byId = new Map(steps.map((s) => [s.id, s]));
  if (byId.size !== steps.length) throw Error('PLAN_DUPLICATE_STEP');
  const seen = new Set<string>(),
    visiting = new Set<string>();
  function visit(id: string) {
    if (visiting.has(id)) throw Error('PLAN_DEPENDENCY_CYCLE');
    if (seen.has(id)) return;
    const s = byId.get(id);
    if (!s) throw Error('PLAN_UNKNOWN_DEPENDENCY');
    visiting.add(id);
    s.dependsOn.forEach(visit);
    visiting.delete(id);
    seen.add(id);
  }
  steps.forEach((s) => visit(s.id));
}

export function satisfies(s: Step, e: Evidence) {
  if (e.action !== s.check) return false;
  if (s.check === 'reproduce') return e.exit === 1 && e.output.includes('true !== false');
  if (['target', 'boundaries', 'regression'].includes(s.check)) return e.exit === 0;
  return Boolean(e.output.trim());
}

export class PlanStore {
  version = 0;
  code = 0;
  steps: Step[] = [];
  evidence: Evidence[] = [];
  revisions: { reason: string; from: number; evidenceIds: string[]; changes: string[] }[] = [];
  constructor(
    readonly budget = 1,
    readonly verify = satisfies,
  ) {}

  create(steps: Step[]) {
    if (this.version || !steps.length) throw Error('INVALID_PLAN');
    validate(steps);
    this.steps = structuredClone(steps);
    this.version = 1;
  }
  get(id: string) {
    const result = this.steps.find((s) => s.id === id);
    if (!result) throw Error('PLAN_UNKNOWN_STEP');
    return result;
  }
  readySteps() {
    return this.steps
      .filter(
        (s) => s.status === 'pending' && s.dependsOn.every((id) => this.get(id).status === 'completed'),
      )
      .map((s) => s.id);
  }
  start(id: string) {
    if (!this.readySteps().includes(id)) throw Error('PLAN_STEP_NOT_READY');
    this.get(id).status = 'in_progress';
  }
  active(id: string) {
    const s = this.get(id);
    if (s.status !== 'in_progress') throw Error('PLAN_STEP_NOT_READY');
    return s;
  }
  fail(id: string) {
    this.active(id).status = 'failed';
  }
  block(id: string) {
    this.active(id).status = 'blocked';
  }
  skip(id: string) {
    if (this.steps.some((s) => s.dependsOn.includes(id))) throw Error('PLAN_SKIP_REQUIRES_REWIRE');
    if (this.get(id).status !== 'pending') throw Error('PLAN_STEP_NOT_READY');
    this.get(id).status = 'skipped';
  }

  // 只有执行成功的工具进入此入口。预期断言失败与工具执行错误分开表示。
  record(entry: Omit<Evidence, 'id' | 'version'>) {
    this.active(entry.stepId);
    if (this.evidence.some((e) => e.callId === entry.callId)) throw Error('DUPLICATE_CALL');
    const id = 'ev-' + (this.evidence.length + 1);
    if (entry.action === 'patch') this.code++;
    this.evidence.push({ ...entry, id, version: this.code });
    return id;
  }
  lookup(id: string) {
    const e = this.evidence.find((e) => e.id === id);
    if (!e) throw Error('PLAN_UNKNOWN_EVIDENCE');
    return e;
  }
  complete(id: string, refs: string[]) {
    const s = this.active(id);
    if (!refs.length) throw Error('PLAN_COMPLETION_REQUIRES_EVIDENCE');
    for (const ref of refs) {
      const e = this.lookup(ref);
      if (e.stepId !== id) throw Error('PLAN_EVIDENCE_STEP_MISMATCH');
      if (e.version !== this.code) throw Error('PLAN_EVIDENCE_STALE');
      // 同版重测以最近一次为准，不能在较新的失败后挑一条早先的通过。
      if (['target', 'boundaries', 'regression', 'reproduce'].includes(s.check)) {
        const latest = this.evidence.findLast(
          (item) => item.stepId === id && item.action === s.check && item.version === this.code,
        );
        if (latest?.id !== ref) throw Error('PLAN_EVIDENCE_SUPERSEDED');
      }
      if (!this.verify(s, e)) throw Error('PLAN_COMPLETION_REJECTED');
    }
    s.evidenceIds = [...refs];
    s.status = 'completed';
  }
  revise(change: Change) {
    if (change.expectedVersion !== this.version) throw Error('PLAN_VERSION_CONFLICT');
    if (this.revisions.length >= this.budget) throw Error('PLAN_MAX_REVISIONS_EXCEEDED');
    if (!change.reason.trim()) throw Error('PLAN_REVISION_REQUIRES_REASON');
    if (!change.evidenceIds.length) throw Error('PLAN_REVISION_REQUIRES_EVIDENCE');
    change.evidenceIds.forEach((id) => {
      if (this.lookup(id).version !== this.code) throw Error('PLAN_EVIDENCE_STALE');
    });

    // 先在副本里替换与改接，再一次提交。失败时不消耗修订预算。
    const candidate = structuredClone(this.steps);
    const old = candidate.find((s) => s.id === change.replace);
    if (!old || old.status !== 'pending' || old.check !== change.next.check)
      throw Error('PLAN_INVALID_REPLACEMENT');
    old.status = 'skipped';
    const changes = ['replace:' + old.id + '->' + change.next.id];
    for (const s of candidate) {
      if (!s.dependsOn.includes(old.id)) continue;
      s.dependsOn = s.dependsOn.map((id) => (id === old.id ? change.next.id : id));
      changes.push('rewire:' + s.id);
    }
    for (const s of [change.next, ...change.add]) {
      candidate.push(step(s.id, s.check, ...s.dependsOn));
      changes.push('add:' + s.id);
    }
    for (const [id, inputs] of Object.entries(change.dependencies)) {
      const s = candidate.find((item) => item.id === id);
      if (!s || s.status !== 'pending') throw Error('PLAN_UNKNOWN_STEP');
      s.dependsOn = [...inputs];
      changes.push('depends:' + id);
    }
    validate(candidate);
    this.steps = candidate;
    this.revisions.push({
      from: this.version,
      reason: change.reason,
      evidenceIds: [...change.evidenceIds],
      changes,
    });
    this.version++;
  }
  missing() {
    const gaps = this.steps.filter((s) => !['completed', 'skipped'].includes(s.status)).map((s) => s.id);
    const current = this.steps
      .filter(
        (s) =>
          s.status === 'completed' && s.evidenceIds.some((id) => this.lookup(id).version === this.code),
      )
      .map((s) => s.check);
    for (const check of ['patch', 'target', 'boundaries', 'regression', 'report'] as const)
      if (!current.includes(check)) gaps.push('r' + this.code + '/' + check);
    return gaps;
  }
  snapshot() {
    if (!this.version) return '尚未创建计划';
    return JSON.stringify({
      version: this.version,
      code: this.code,
      ready: this.readySteps(),
      steps: this.steps,
      evidence: this.evidence.map(({ output, ...meta }) => meta),
    });
  }
}
