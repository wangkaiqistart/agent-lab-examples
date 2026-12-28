import { resolve } from 'node:path';

export type Paths = { project: string; repo: string; artifacts: string; target: string };
export function paths(input: Partial<Paths> = {}): Paths {
  const project = resolve(input.project ?? resolve(import.meta.dirname, '..'));
  return {
    project,
    repo: resolve(input.repo ?? resolve(project, '../login_demo')),
    artifacts: resolve(input.artifacts ?? resolve(project, 'artifacts')),
    target: input.target ?? 'artifacts/login-flow.md',
  };
}
