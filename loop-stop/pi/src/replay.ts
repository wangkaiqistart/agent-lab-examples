import {
  createFauxCore,
  fauxAssistantMessage,
  fauxToolCall,
  type FauxResponseStep,
  type Message,
} from '@earendil-works/pi-ai';
import type { StreamFn } from '@earendil-works/pi-agent-core';

export const final = (text = '已写好流程说明') => fauxAssistantMessage(text);
export const action = (id: string, name: string, args: Record<string, unknown>) =>
  fauxAssistantMessage(fauxToolCall(name, args, { id }), { stopReason: 'toolUse' });

export function tour(): FauxResponseStep[] {
  return [
    action('C1', 'list_files', {}),
    action('C2', 'search_code', { query: 'login' }),
    action('C3', 'read_file', { path: 'route.ts' }),
    action('C4', 'read_file', { path: 'service.ts' }),
    action('C5', 'search_code', { query: 'findUser' }),
    action('C6', 'read_file', { path: 'repository.ts' }),
    (context) => {
      const seen = context.messages.filter(
        (row) => row.role === 'toolResult' && row.toolName === 'read_file' && !row.isError,
      );
      if (seen.length !== 3) return final('取证不完整');
      return action('C7', 'write_file', {
        path: 'artifacts/login-flow.md',
        content:
          [
            '# 登录路径',
            'route.ts 将已核实的编号传给 login。',
            'service.ts 调用 findUser，找不到用户或当前时间已到截止点时返回未激活。',
            'repository.ts 从本地 Map 查询记录。',
          ].join('\n') + '\n',
      });
    },
    final('写入结果见 artifacts/login-flow.md，依据 route.ts、service.ts 与 repository.ts。'),
  ];
}

export function replay(steps: FauxResponseStep[] = tour()) {
  const mock = createFauxCore({});
  mock.setResponses(steps);
  const inputs: Message[][] = [];
  const stream: StreamFn = (model, context, options) => {
    inputs.push(structuredClone(context.messages));
    return mock.streamSimple(model, context, options);
  };
  return { model: mock.getModel(), stream, inputs };
}
