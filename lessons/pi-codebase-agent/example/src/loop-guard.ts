import type { AgentMessage } from '@earendil-works/pi-agent-core';
import type { AssistantMessage } from '@earendil-works/pi-ai';

type Stop = 'COMPLETED' | 'ABORTED' | 'MODEL_ERROR' | 'REPEATED_ACTION' | 'MAX_TURNS_EXCEEDED';
function canonical(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(canonical);
  if (value && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value)
        .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
        .map(([k, v]) => [k, canonical(v)]),
    );
  }
  return value;
}

export class LoopGuard {
  turn = 0;
  reason?: Stop;
  counts = new Map<string, number>();
  pending: AgentMessage[] = [];
  // pi 先发布完整的助手消息，再逐个执行工具。提前核对整批，避免第一项已经落地。
  private readonly ids = new Set<string>();

  checkReply(message: AssistantMessage) {
    if (message.stopReason === 'aborted') this.reason ??= 'ABORTED';
    if (message.stopReason === 'error' || message.stopReason === 'length') {
      this.reason ??= 'MODEL_ERROR';
    }
    if (this.reason) return;
    const calls = message.content.filter((part) => part.type === 'toolCall');
    if (message.stopReason === 'toolUse' && calls.length === 0) this.reason = 'MODEL_ERROR';
    for (const { id } of calls) {
      if (typeof id !== 'string' || !id.trim() || this.ids.has(id)) {
        this.reason = 'MODEL_ERROR';
        return;
      }
      this.ids.add(id);
    }
  }

  constructor(readonly limit = 12) {
    if (!Number.isSafeInteger(limit) || limit < 1) throw new Error('INVALID_LIMIT');
  }
  stop(reason: Stop) {
    this.reason ??= reason;
  }

  before(name: string, args: unknown) {
    if (this.reason) return this.reason;
    const key = JSON.stringify([name, canonical(args)]);
    const count = (this.counts.get(key) ?? 0) + 1;
    this.counts.set(key, count);
    if (count > 2) this.stop('REPEATED_ACTION');
    return this.reason;
  }

  // 轮数耗尽先停。只有模型没有再提工具请求，才发起业务验收。
  afterTurn(hasTools: boolean, missing: () => string[]) {
    if (this.turn >= this.limit) this.stop('MAX_TURNS_EXCEEDED');
    if (!this.reason && !hasTools) {
      const gaps = missing();
      if (!gaps.length) this.stop('COMPLETED');
      else
        this.pending.push({
          role: 'user',
          timestamp: Date.now(),
          content: 'FINAL_REJECTED 请继续补齐 ' + gaps.join('、'),
        });
    }
    return this.reason !== undefined;
  }
}
