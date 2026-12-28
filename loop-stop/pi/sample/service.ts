import { findUser } from './repository.js';

export function login(verifiedId: string, now: number) {
  const user = findUser(verifiedId);
  if (!user || now >= user.expiresAt) return { active: false };
  return { active: true, name: user.name };
}
