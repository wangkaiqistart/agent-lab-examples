import assert from 'node:assert/strict';
import { subscribe, type Cursor } from './browser.ts';

const port = Number(process.env.PORT ?? 8000);
assert(Number.isInteger(port) && port > 0 && port <= 65535, 'PORT 需要是 1 到 65535 的端口号');
const base = `http://127.0.0.1:${port}/v1/runs`;
const response = await fetch(base, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ prompt: '订单到哪了？' }),
});
assert.equal(response.status, 201);
const cursor: Cursor = { id: (await response.json()).run_id, last: -1, text: '' };
await subscribe(base, cursor, 1); // 只收运行起点和第一个正文片段
assert.equal(cursor.text, '收到');
console.log('断开订阅', cursor.last, cursor.text);
await subscribe(base, cursor);
assert.equal(cursor.text, '收到问题：订单到哪了？');
assert.equal(cursor.terminal, 'run.completed');
console.log('接回同一次运行', cursor.last, cursor.text, cursor.terminal);
