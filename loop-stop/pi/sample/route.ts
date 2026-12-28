import { login } from './service.js';

// 独立教学样本，输入是上游已经核实的用户编号。
export function route(verifiedId: string, now: number) {
  return login(verifiedId, now);
}
