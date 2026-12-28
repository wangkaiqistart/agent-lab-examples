const users = new Map([['A7', { name: '访客', expiresAt: 100 }]]);

export function findUser(id: string) {
  return users.get(id);
}
