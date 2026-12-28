import type { AgentLoopConfig, AgentMessage } from '@earendil-works/pi-agent-core';
import type { AssistantMessage } from '@earendil-works/pi-ai';

export function fingerprint(name: string, args: unknown) {
  return JSON.stringify([name, args], (_key, value) => {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return value;
    return Object.fromEntries(
      Object.keys(value)
        .sort()
        .map((k) => [k, value[k]]),
    );
  });
}

type Reason = 'REPEATED_ACTION' | 'MAX_TURNS_EXCEEDED' | 'ABORTED' | 'MODEL_ERROR' | 'COMPLETED';
export class LoopGuard {
  turn = 0;
  reason?: Reason;
  reads = new Set<string>();
  writes = new Set<string>();
  counts = new Map<string, number>();
  feedback: AgentMessage[] = [];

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

  constructor(
    readonly limit: number,
    readonly target: string,
  ) {
    if (!Number.isInteger(limit) || limit < 1) throw new Error('轮数无效');
  }

  missing() {
    const gaps = [];
    if (this.reads.size < 3) gaps.push('还需读取 ' + (3 - this.reads.size) + ' 个不同的源码文件');
    if (!this.writes.has(this.target)) gaps.push('未生成 ' + this.target);
    return gaps;
  }

  hooks(
    signal?: AbortSignal,
  ): Pick<
    AgentLoopConfig,
    'beforeToolCall' | 'afterToolCall' | 'shouldStopAfterTurn' | 'getFollowUpMessages'
  > {
    return {
      beforeToolCall: async ({ toolCall, args }) => {
        if (signal?.aborted) this.reason ??= 'ABORTED';
        if (this.reason) return { block: true, reason: this.reason };
        const key = fingerprint(toolCall.name, args);
        const count = (this.counts.get(key) ?? 0) + 1;
        this.counts.set(key, count);
        if (count >= 3) this.reason ??= 'REPEATED_ACTION';
        if (this.reason) return { block: true, reason: this.reason };
      },
      afterToolCall: async ({ toolCall, result, isError }) => {
        const detail = result.details;
        if (isError || detail?.code !== 'OK' || detail.toolCallId !== toolCall.id || !detail.path)
          return undefined;
        if (toolCall.name === 'read_file') this.reads.add(detail.path);
        if (toolCall.name === 'write_file') this.writes.add(detail.path);
        return undefined;
      },
      shouldStopAfterTurn: ({ message, toolResults }) => {
        if (signal?.aborted) this.reason ??= 'ABORTED';
        if (this.turn >= this.limit) this.reason ??= 'MAX_TURNS_EXCEEDED';
        if (this.reason) return true;
        if (toolResults.length) return false;
        if (message.stopReason !== 'stop') {
          this.reason = 'MODEL_ERROR';
          return true;
        }
        const gaps = this.missing();
        if (!gaps.length) {
          this.reason = 'COMPLETED';
          return true;
        }
        this.feedback.push({
          role: 'user',
          timestamp: Date.now(),
          content: 'FINAL_REJECTED ' + gaps.join('，') + '。请继续调用工具补齐证据。',
        });
        return false;
      },
      getFollowUpMessages: async () => this.feedback.splice(0),
    };
  }
}
