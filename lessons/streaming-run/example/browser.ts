// 约定服务端总是返回 id、event 和 JSON data。每个游标只属于一个 Run。
export type Cursor = { id: string; last: number; text: string; terminal?: string };
type Entry = { run_id: string; seq: number; type: string; data: { delta?: string } };

export function accept(cursor: Cursor, frame: string) {
  const lines = frame.split(/\r?\n/);
  const data = lines
    .filter((x) => x.startsWith('data:'))
    .map((x) => x.slice(5))
    .join('\n');
  if (!data) return; // 忽略心跳
  const row: Entry = JSON.parse(data);
  const id = lines
    .find((x) => x.startsWith('id:'))
    ?.slice(3)
    .trim();
  const kind = lines
    .find((x) => x.startsWith('event:'))
    ?.slice(6)
    .trim();
  if (
    row.run_id !== cursor.id ||
    String(row.seq) !== id ||
    row.type !== kind ||
    !Number.isSafeInteger(row.seq) ||
    row.seq < 0
  )
    throw new Error('无法确认事件来源');
  if (row.seq <= cursor.last) return; // 重连可能重复送达
  if (row.seq !== cursor.last + 1) throw new Error('需要从上一个游标重放');
  if (cursor.terminal) throw new Error('收到终态后的事件');
  if (row.type === 'text.delta') {
    if (typeof row.data.delta !== 'string') throw new Error('缺少正文');
    cursor.text += row.data.delta;
  }
  if (['run.completed', 'run.cancelled', 'run.failed'].includes(row.type)) {
    cursor.terminal = row.type;
  }
  cursor.last = row.seq;
}

export async function consume(response: Response, cursor: Cursor, stopAt = Infinity) {
  if (!response.ok || !response.body) throw new Error('订阅失败 ' + response.status);
  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8', { fatal: true });
  let buffer = '';
  try {
    for (;;) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      let split: RegExpExecArray | null;
      while ((split = /\r?\n\r?\n/.exec(buffer))) {
        accept(cursor, buffer.slice(0, split.index));
        buffer = buffer.slice(split.index + split[0].length);
        // 主动断开这次订阅，未处理的字节留给下次重放。
        if (cursor.last >= stopAt || cursor.terminal) return;
      }
      if (done) throw new Error('未收到终态，请从最后处理的序号重连');
    }
  } finally {
    await reader.cancel();
    reader.releaseLock();
  }
}

export async function subscribe(base: string, cursor: Cursor, stopAt = Infinity) {
  const response = await fetch(base + '/' + cursor.id + '/events', {
    headers: { 'Last-Event-ID': String(cursor.last) },
  });
  return consume(response, cursor, stopAt);
}
