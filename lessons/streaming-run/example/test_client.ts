import assert from 'node:assert/strict';
import { accept, consume, type Cursor } from './browser.ts';

function frame(seq: number, type: string, delta?: string) {
  const event = { run_id: 'abc', seq, type, data: { delta } };
  return 'id: ' + seq + '\nevent: ' + type + '\ndata: ' + JSON.stringify(event) + '\n\n';
}

function empty(): Cursor {
  return { id: 'abc', last: -1, text: '' };
}

const start = frame(0, 'run.started');
const first = frame(1, 'text.delta', '订');
const second = frame(2, 'text.delta', '单');
const done = frame(3, 'run.completed');
const stream = start + first + ': heartbeat\n\n' + first + second + done;
let checks = 0;
for (const payload of [stream, stream.replaceAll('\n', '\r\n')]) {
  const bytes = new TextEncoder().encode(payload);
  // 拆分点逐字节移动，同时覆盖粘包、中文跨块和 CRLF 被截断。
  for (let i = 0; i <= bytes.length; i++) {
    const cursor = empty();
    const body = new ReadableStream({
      start(controller) {
        controller.enqueue(bytes.slice(0, i));
        controller.enqueue(bytes.slice(i));
        controller.close();
      },
    });
    await consume(new Response(body), cursor);
    assert.deepEqual(cursor, { id: 'abc', last: 3, text: '订单', terminal: 'run.completed' });
    checks++;
  }
}
const cursor = empty();
await assert.rejects(consume(new Response(start + first + second.slice(0, 12)), cursor), /未收到终态/);
assert.equal(cursor.last, 1);
assert.throws(() => accept(cursor, done), /重放/);
assert.throws(() => accept(cursor, second.replace('abc', 'other')), /来源/);
assert.equal(cursor.last, 1);
await consume(new Response(second + done), cursor);
assert.equal(cursor.text, '订单');
console.log('分块组合', checks, '去重、缺口、断线和跨运行拒绝通过');
