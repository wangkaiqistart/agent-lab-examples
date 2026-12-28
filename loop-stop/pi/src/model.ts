import { createModels, createProvider, envApiKeyAuth, type Model } from '@earendil-works/pi-ai';
import * as api from '@earendil-works/pi-ai/api/openai-completions';
import type { StreamFn } from '@earendil-works/pi-agent-core';

// 仅在明确选择网关模式时装配。默认演示不读取环境变量。
export function gateway() {
  const model: Model<'openai-completions'> = {
    id: 'agent-default',
    provider: 'local-gateway',
    name: '教学网关',
    api: 'openai-completions',
    baseUrl: process.env.GATEWAY_BASE_URL || 'http://127.0.0.1:8000/v1',
    reasoning: false,
    input: ['text'],
    contextWindow: 32768,
    maxTokens: 4096,
    cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0 },
  };
  const models = createModels();
  models.setProvider(
    createProvider({
      id: model.provider,
      name: '教学网关',
      models: [model],
      api,
      auth: { apiKey: envApiKeyAuth('教学网关', ['GATEWAY_API_KEY']) },
    }),
  );
  const stream: StreamFn = (selected, context, options) => {
    if (!process.env.GATEWAY_API_KEY) throw new Error('缺少网关配置');
    return models.streamSimple(selected, context, { signal: options?.signal, maxRetries: 0 });
  };
  return { model, models, stream };
}
