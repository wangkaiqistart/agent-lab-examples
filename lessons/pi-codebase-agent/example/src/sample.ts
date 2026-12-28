import { mkdir, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { loginSources } from './scenario.js';

// 只供离线阅读实验使用的三段独立教材。它们只被当作文本读取。
export async function sample(folder: string) {
  const files = [
    'import { login } from "../services/auth-service.js"\n' +
      'export const post = (user, pass) => login(user, pass) ? 200 : 401',
    'import { findByEmail } from "../repositories/user-repository.js"\n' +
      'export function login(email, pass) {\n' +
      '  return verify(pass, findByEmail(email)) ? issueAccessToken(email) : undefined\n}',
    'export const findByEmail = email => users.find(user => user.email === email)',
  ];
  for (const [i, name] of loginSources.entries()) {
    const file = join(folder, name);
    await mkdir(dirname(file), { recursive: true });
    await writeFile(file, files[i], { flag: 'wx' });
  }
  return folder;
}
