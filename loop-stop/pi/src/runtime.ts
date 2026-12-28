import { lstat, mkdir, readFile, readdir, realpath, writeFile } from 'node:fs/promises';
import { dirname, extname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Type, type TSchema } from 'typebox';
import { Value } from 'typebox/value';

const project = fileURLToPath(new URL('../', import.meta.url));
export function paths(repoRoot = join(project, 'sample'), outputRoot = join(project, 'artifacts')) {
  return {
    repoRoot: resolve(repoRoot),
    outputRoot: resolve(outputRoot),
    target: 'artifacts/login-flow.md',
  };
}
export type Area = ReturnType<typeof paths>;
const text = Type.String({ pattern: '\\S', maxLength: 512 });
const optional = Type.Optional(text);
const fields = (items: Record<string, TSchema>) => Type.Object(items, { additionalProperties: false });
export const definitions = [
  { name: 'list_files', description: '按相对路径列出示例源码', parameters: fields({ path: optional }) },
  {
    name: 'search_code',
    description: '按字面词查找源码行',
    parameters: fields({ query: text, path: optional }),
  },
  { name: 'read_file', description: '读取指定源码', parameters: fields({ path: text }) },
  {
    name: 'write_file',
    description: '只提交登录流程说明',
    parameters: fields({ path: text, content: Type.String({ pattern: '\\S', maxLength: 16000 }) }),
  },
];
type Output = { ok: boolean; code: string; view: string; path?: string };
const reject = (code: string): Output => ({ ok: false, code, view: code });
const accept = (view: string, path?: string): Output => ({ ok: true, code: 'OK', view, path });
const extensions = new Set(['.ts', '.js', '.py', '.json', '.md']);
const ignored = new Set(['node_modules', '.git', 'dist', 'artifacts']);
function within(root: string, file: string) {
  const name = relative(root, file);
  return !isAbsolute(name) && name !== '..' && !name.startsWith('..' + sep);
}

async function walk(folder: string, signal?: AbortSignal): Promise<string[]> {
  const all: string[] = [];
  for (const entry of await readdir(folder, { withFileTypes: true })) {
    signal?.throwIfAborted();
    if (entry.isSymbolicLink() || ignored.has(entry.name) || entry.name.startsWith('.')) continue;
    const file = join(folder, entry.name);
    if (entry.isDirectory()) all.push(...(await walk(file, signal)));
    else if (entry.isFile() && extensions.has(extname(file))) all.push(file);
    if (all.length > 500) throw new Error('教学样本太大');
  }
  return all.sort();
}

export class Runtime {
  readonly calls: { id: string; name: string }[] = [];
  constructor(readonly area: Area) {}

  async invoke(id: string, name: string, input: unknown, signal?: AbortSignal): Promise<Output> {
    const tool = definitions.find((d) => d.name === name);
    if (!tool) return reject('UNKNOWN_TOOL');
    if (!Value.Check(tool.parameters, input)) return reject('INVALID_ARGUMENT');
    const args = input as Record<string, string>;
    try {
      signal?.throwIfAborted();
      if (name === 'write_file') {
        if (args.path !== this.area.target) return reject('PATH_DENIED');
        const folder = this.area.outputRoot;
        await mkdir(folder, { recursive: true });
        if ((await lstat(folder)).isSymbolicLink()) return reject('PATH_DENIED');
        const repo = await realpath(this.area.repoRoot);
        const target = join(await realpath(folder), 'login-flow.md');
        if (within(repo, target) || dirname(target) !== (await realpath(folder)))
          return reject('PATH_DENIED');
        signal?.throwIfAborted();
        this.calls.push({ id, name });
        // 文件已存在时拒绝覆盖，调用者要选择新的产物目录。
        await writeFile(target, args.content, { encoding: 'utf8', flag: 'wx', signal });
        return accept('已写入 ' + args.path, args.path);
      }
      const root = await realpath(this.area.repoRoot);
      const path = args.path ?? '.';
      const file = resolve(root, path);
      if (
        isAbsolute(path) ||
        !within(root, file) ||
        relative(root, file)
          .split(sep)
          .some((part) => ignored.has(part) || part.startsWith('.'))
      )
        return reject('PATH_DENIED');
      const canonical = await realpath(file);
      if (!within(root, canonical) || canonical !== file) return reject('PATH_DENIED');
      const label = (f: string) => relative(root, f).split(sep).join('/');
      const load = async (f: string) => {
        const info = await lstat(f);
        if (!info.isFile() || info.size > 32000) throw new Error('文件不适用');
        return readFile(f, { encoding: 'utf8', signal });
      };
      signal?.throwIfAborted();
      this.calls.push({ id, name });
      if (name === 'read_file') {
        if (!extensions.has(extname(file))) return reject('PATH_DENIED');
        return accept(await load(file), label(file));
      }
      const files = await walk(file, signal);
      if (name === 'list_files') return accept(files.map(label).join('\n'));
      const hits: string[] = [];
      for (const candidate of files) {
        signal?.throwIfAborted();
        const lines = (await load(candidate)).split('\n');
        for (const [n, line] of lines.entries()) {
          if (line.includes(args.query))
            hits.push(label(candidate) + ':' + (n + 1) + ' ' + line.trim().slice(0, 160));
          if (hits.length === 20) return accept(hits.join('\n'));
        }
      }
      return accept(hits.join('\n') || '没有匹配');
    } catch (err) {
      if (signal?.aborted) return reject('ABORTED');
      return reject((err as NodeJS.ErrnoException).code === 'EEXIST' ? 'ALREADY_EXISTS' : 'IO_ERROR');
    }
  }
}
