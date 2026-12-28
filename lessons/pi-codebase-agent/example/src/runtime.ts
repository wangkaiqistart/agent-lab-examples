import { lstat, mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { extname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import type { Paths } from './run-context.js';

type Receipt = { id: string; path?: string; text: string; ok: boolean; code: string };
const extensions = new Set(['.ts', '.tsx', '.js', '.md', '.py']);
const skip = new Set(['node_modules', 'dist', 'coverage', 'artifacts']);
class Refused extends Error {}

function checkPart(s: string) {
  if (!s || s.startsWith('.') || skip.has(s) || /[\\\x00]/.test(s)) throw new Refused('PATH_DENIED');
}

// 面向静态、已授权的代码目录。拒绝符号链接，每个目录只按相对路径访问。
async function source(root: string, requested: string) {
  if (isAbsolute(requested)) throw new Refused('PATH_DENIED');
  const file = resolve(root, requested);
  const rel = relative(root, file);
  if (isAbsolute(rel) || rel === '..' || rel.startsWith('..' + sep)) throw new Refused('PATH_DENIED');
  let current = root;
  if ((await lstat(current)).isSymbolicLink()) throw new Refused('PATH_DENIED');
  if (rel)
    for (const part of rel.split(sep)) {
      checkPart(part);
      current = join(current, part);
      if ((await lstat(current)).isSymbolicLink()) throw new Refused('PATH_DENIED');
    }
  return { file, rel: rel.split(sep).join('/') || '.' };
}

async function text(file: string) {
  const stat = await lstat(file);
  if (!stat.isFile() || !extensions.has(extname(file)) || stat.size > 64000)
    throw new Refused('UNSUPPORTED_FILE');
  return readFile(file, 'utf8');
}

export class Runtime {
  readonly calls = new Map<string, number>();
  readonly log: Receipt[] = [];
  constructor(readonly roots: Paths) {}

  async execute(id: string, name: string, raw: unknown, signal?: AbortSignal): Promise<Receipt> {
    const finish = (code: string, text: string, path?: string) => {
      const result = { id, ok: code === 'OK', code, text, path };
      this.log.push(result);
      return result;
    };
    try {
      signal?.throwIfAborted();
      const { repo, artifacts, target } = this.roots;
      if (!['write_file', 'read_file', 'list_files', 'search_code'].includes(name))
        throw new Refused('UNKNOWN_TOOL');
      const args = raw as Record<string, unknown>;
      const field = (key: string, fallback?: string) => {
        const value = args[key] === undefined ? fallback : args[key];
        if (typeof value !== 'string' || !value.trim()) throw new Refused('INVALID_ARGUMENT');
        return value;
      };
      const count = () => this.calls.set(name, (this.calls.get(name) ?? 0) + 1);
      if (name === 'write_file') {
        const path = field('path'),
          body = field('content');
        if (path !== target || !/^artifacts\/[\w-]+\.md$/.test(path)) throw new Refused('PATH_DENIED');
        if (body.length > 16000) throw new Refused('TOO_LONG');
        const file = resolve(artifacts, path.slice('artifacts/'.length));
        await mkdir(artifacts, { recursive: true });
        if ((await lstat(artifacts)).isSymbolicLink()) throw new Refused('PATH_DENIED');
        signal?.throwIfAborted();
        count();
        // 排他创建，不覆盖已存在的笔记或符号链接。
        await writeFile(file, body, { flag: 'wx', signal });
        return finish('OK', path, path);
      }
      const item = await source(repo, field('path', name === 'read_file' ? undefined : '.'));
      if (name === 'read_file') {
        count();
        const body = await text(item.file);
        if (body.length > 12000) throw new Refused('TOO_LONG');
        return finish('OK', body, item.rel);
      }
      const query = name === 'search_code' ? field('query') : '';
      const hits: string[] = [];
      let visits = 0;
      count();
      const walk = async (dir: string) => {
        for (const entry of (await readdir(dir, { withFileTypes: true })).sort((a, b) =>
          a.name.localeCompare(b.name),
        )) {
          signal?.throwIfAborted();
          if (++visits > 1000 || hits.length >= 80) throw new Refused('LIMIT_EXCEEDED');
          if (entry.name.startsWith('.') || skip.has(entry.name) || entry.isSymbolicLink()) continue;
          const file = join(dir, entry.name);
          if (entry.isDirectory()) await walk(file);
          if (!entry.isFile() || !extensions.has(extname(entry.name))) continue;
          const rel = relative(repo, file).split(sep).join('/');
          if (!query) hits.push(rel);
          else if ((await lstat(file)).size <= 64000) {
            const lines = (await text(file)).split('\n');
            const line = lines.findIndex((s) => s.includes(query));
            if (line >= 0) hits.push(rel + ':' + (line + 1));
          }
        }
      };
      await walk(item.file);
      return finish('OK', hits.sort().join('\n') || 'NO_MATCH');
    } catch (error) {
      const code = signal?.aborted ? 'ABORTED' : error instanceof Refused ? error.message : 'IO_ERROR';
      return finish(code, code);
    }
  }
}
