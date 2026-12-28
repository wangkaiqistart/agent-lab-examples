import { randomUUID } from 'node:crypto';
import { runAgentLoop, type AgentLoopConfig, type AgentTool } from '@earendil-works/pi-agent-core';
import type { Driver } from './model.js';
import { LoopGuard } from './loop-guard.js';

export type Task = {
  goal: string;
  prompt(): string;
  tools: AgentTool[];
  missing(): string[];
  allow?(tool: string, args: unknown): string | undefined;
  observe(callId: string, tool: string, details: unknown): void;
};

export async function run(
  task: Task,
  driver: Driver,
  options: {
    limit?: number;
    signal?: AbortSignal;
    onText?: (text: string) => void;
  } = {},
) {
  const guard = new LoopGuard(options.limit);
  const trace: { turn: number; event: string; id?: string; tool?: string; error?: boolean }[] = [];
  const runId = randomUUID();
  const config: AgentLoopConfig = {
    model: driver.model,
    maxRetries: 0,
    toolExecution: 'sequential',
    convertToLlm: (messages) =>
      messages.filter((m) => m.role === 'user' || m.role === 'assistant' || m.role === 'toolResult'),
    beforeToolCall: async ({ toolCall, args }) => {
      const reason = guard.before(toolCall.name, args) || task.allow?.(toolCall.name, args);
      if (reason) return { block: true, reason };
    },
    afterToolCall: async ({ isError, result, toolCall }) => {
      if (!isError) task.observe(toolCall.id, toolCall.name, result.details);
      return undefined;
    },
    shouldStopAfterTurn: ({ toolResults, message }) => {
      if (options.signal?.aborted) guard.stop('ABORTED');
      if (message.stopReason === 'length') guard.stop('MODEL_ERROR');
      return guard.afterTurn(toolResults.length > 0, () => task.missing());
    },
    getSteeringMessages: async () => [],
    getFollowUpMessages: async () => guard.pending.splice(0),
    // 替换系统提示词。历史工具结果由 pi 保留，不把旧计划再追加一次。
    prepareNextTurn: ({ context }) => ({ context: { ...context, systemPrompt: task.prompt() } }),
  };
  const messages = await runAgentLoop(
    [{ role: 'user', content: task.goal, timestamp: Date.now() }],
    { messages: [], tools: task.tools, systemPrompt: task.prompt() },
    config,
    (event) => {
      if (event.type === 'turn_start') guard.turn++;
      if (event.type === 'message_update' && event.assistantMessageEvent.type === 'text_delta') {
        options.onText?.(event.assistantMessageEvent.delta);
      }
      if (event.type === 'turn_end' && event.message.role === 'assistant') {
        if (event.message.stopReason === 'aborted') guard.stop('ABORTED');
        if (event.message.stopReason === 'error') guard.stop('MODEL_ERROR');
      }
      if (event.type === 'tool_execution_start' || event.type === 'tool_execution_end') {
        trace.push({
          turn: guard.turn,
          event: event.type,
          tool: event.toolName,
          id: event.toolCallId,
          error: event.type === 'tool_execution_end' ? event.isError : undefined,
        });
      } else if (event.type === 'turn_start' || event.type === 'agent_end') {
        trace.push({ turn: guard.turn, event: event.type });
      }
    },
    options.signal,
    driver.stream,
  );
  return { runId, turns: guard.turn, reason: guard.reason, trace, messages };
}
