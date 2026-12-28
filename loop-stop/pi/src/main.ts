import { join } from 'node:path';
import { analyze } from './agent-runner.js';
import { paths, Runtime } from './runtime.js';
import { gateway } from './model.js';
import { replay } from './replay.js';

const online = process.argv.includes('--gateway');
if (online && !process.env.GATEWAY_API_KEY) throw new Error('网关模式需要显式配置');
const area = paths();
const runtime = new Runtime({ ...area, outputRoot: join(area.outputRoot, String(Date.now())) });
const result = await analyze({
  ...(online ? gateway() : replay()),
  runtime,
  onDelta: (text) => process.stdout.write(text),
});
const { runId, turn, reason, reads, writes, trace } = result;
console.log(
  '\n' +
    JSON.stringify(
      { runId, turn, reason, reads, writes, trace, folder: runtime.area.outputRoot },
      null,
      2,
    ),
);
if (reason !== 'COMPLETED') process.exitCode = 1;
