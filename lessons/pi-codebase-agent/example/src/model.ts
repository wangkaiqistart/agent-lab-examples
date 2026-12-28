import type { StreamFn } from '@earendil-works/pi-agent-core';
import { createModels, createProvider, envApiKeyAuth, type Model } from '@earendil-works/pi-ai';
import { openAICompletionsApi } from '@earendil-works/pi-ai/api/openai-completions.lazy';
import { fauxProvider, type FauxResponseStep } from '@earendil-works/pi-ai/providers/faux';

export type Driver = { model: Model<string>; stream: StreamFn };

// 每次运行都有独立的响应队列。脚本只决定模型说什么，循环仍由 pi 控制。
export function recorded(steps: FauxResponseStep[], speed = 50000): Driver {
  const faux = fauxProvider({ tokensPerSecond: speed, tokenSize: { min: 1, max: 8 } });
  faux.setResponses(steps);
  return { model: faux.getModel(), stream: faux.provider.streamSimple.bind(faux.provider) };
}

export function gateway(): Driver {
  if (!process.env.GATEWAY_API_KEY) throw new Error('缺少环境变量 GATEWAY_API_KEY');
  const model: Model<'openai-completions'> = {
    id: 'agent-default',
    name: 'Agent',
    api: 'openai-completions',
    provider: 'learning-gateway',
    baseUrl: process.env.GATEWAY_BASE_URL || 'http://127.0.0.1:8000/v1',
    input: ['text'],
    reasoning: false,
    contextWindow: 32000,
    maxTokens: 4096,
    cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0 },
  };
  const models = createModels();
  models.setProvider(
    createProvider({
      id: model.provider,
      name: 'Gateway',
      baseUrl: model.baseUrl,
      models: [model],
      auth: { apiKey: envApiKeyAuth('Gateway', ['GATEWAY_API_KEY']) },
      api: openAICompletionsApi(),
    }),
  );
  return { model, stream: models.streamSimple.bind(models) };
}
