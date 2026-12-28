import {
  fauxAssistantMessage as reply,
  fauxToolCall as call,
} from '@earendil-works/pi-ai/providers/faux';

export const loginSources = [
  'src/routes/login.ts',
  'src/services/auth-service.ts',
  'src/repositories/user-repository.ts',
];
export const report = [
  '# 登录流程',
  ...loginSources.map((path) => '- ' + path),
  '路由接收请求，服务按邮箱查用户并核对密码。成功后签发令牌，密码不匹配时返回 401。',
].join('\n');

// 第一次故意提前结束。后续动作固定，便于观察程序在什么位置纠正它。
export const sequence = () => [
  reply('我已经了解了登录流程。'),
  reply(call('search_code', { query: 'login' }, { id: 'c1' })),
  reply(loginSources.map((path, i) => call('read_file', { path }, { id: 'c' + (i + 2) }))),
  reply(call('write_file', { path: 'artifacts/login-flow.md', content: report }, { id: 'c5' })),
  reply('已写入登录说明。'),
];
