import type { AgentTool } from '@earendil-works/pi-agent-core';
import { definitions, type Runtime } from './runtime.js';

export function tools(runtime: Runtime): AgentTool[] {
  return definitions.map((def) => ({
    ...def,
    label: def.name,
    executionMode: 'sequential',
    async execute(toolCallId, args, signal) {
      const res = await runtime.invoke(toolCallId, def.name, args, signal);
      if (!res.ok) throw new Error(res.code);
      return {
        content: [{ type: 'text', text: res.view }],
        details: { toolCallId, code: res.code, path: res.path },
      };
    },
  }));
}
