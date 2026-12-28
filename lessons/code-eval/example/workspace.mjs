import { createHash } from "node:crypto"
import { spawnSync } from "node:child_process"
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

const route = 'import { active } from "./session.mjs"\nexport const login = now => active(now)\n'
const oldRule = "export const active = now => now <= 20\n"
const newRule = "export const active = now => now < 20\n"
const checks = 'import { login } from "../route.mjs"\n' +
  'import assert from "node:assert/strict"\n' +
  'assert.equal(login(19), true)\nassert.equal(login(21), false)\n'
const boundary = 'import { login } from "../../route.mjs"\n' +
  'import assert from "node:assert/strict"\nassert.equal(login(20), false)\n'

// 每个场景使用全新的目录，只运行例子自己生成的文件。
export function fixture() {
  const root = mkdtempSync(join(tmpdir(), "login-case-"))
  mkdirSync(join(root, "tests/generated"), {recursive: true})
  writeFileSync(join(root, "route.mjs"), route)
  writeFileSync(join(root, "session.mjs"), oldRule)
  writeFileSync(join(root, "tests/base.mjs"), checks)
  return root
}

const read = (root, path) => readFileSync(join(root, path), "utf8")
const add = (root, path, body) => writeFileSync(join(root, path), body, {flag: "wx"})

export function explain(root, approved) {
  if (approved !== true) return "waiting"
  const source = read(root, "route.mjs")
  const version = read(root, "session.mjs")
  if (source !== route || ![oldRule, newRule].includes(version)) {
    throw Error("样本已改变，请重新核对")
  }
  const entry = source.split("\n")[1]
  const rule = version.trimEnd()
  const edge = rule.includes("<=") ? "仍有效" : "已失效"
  add(root, "login.md", [
    "# 登录检查", "login 调用 active，到期时刻 20 " + edge + "。",
    "route.mjs:2 " + entry, "session.mjs:1 " + rule
  ].join("\n"))
  return "written"
}

function fingerprint(root) {
  const files = ["route.mjs", "session.mjs", "tests/base.mjs", "tests/generated/end.mjs"]
  const items = files.map(path => [path, read(root, path)])
  return createHash("sha256").update(JSON.stringify(items)).digest("hex")
}

function check(root, file, expected) {
  if (read(root, "route.mjs") !== route || read(root, "session.mjs") !== expected ||
      read(root, "tests/base.mjs") !== checks || read(root, "tests/generated/end.mjs") !== boundary) {
    throw Error("测试或源码偏离样本")
  }
  const child = spawnSync(process.execPath, [file], {
    cwd: root, timeout: 5000, encoding: "utf8", env: {}
  })
  if (child.error || child.signal || child.status === null) throw Error("测试未正常退出")
  return {code: child.status, log: child.stderr}
}

// 批准只覆盖本例的固定动作。真实工程要把每次授权绑定到操作和文件版本。
export function repair(root, approved) {
  if (approved !== true) return {status: "waiting"}
  if (read(root, "tests/base.mjs") !== checks || read(root, "session.mjs") !== oldRule ||
      read(root, "route.mjs") !== route) throw Error("测试或源码偏离样本")
  add(root, "tests/generated/end.mjs", boundary)
  const base = check(root, "tests/base.mjs", oldRule)
  const before = check(root, "tests/generated/end.mjs", oldRule)
  if (base.code !== 0 || before.code !== 1 || !before.log.includes("ERR_ASSERTION")) {
    throw Error("新增用例没有单独复现到期问题")
  }
  writeFileSync(join(root, "session.mjs"), newRule)
  const version = fingerprint(root)
  const after = ["tests/base.mjs", "tests/generated/end.mjs"].map(path => check(root, path, newRule))
  const passed = after.every(result => result.code === 0) && version === fingerprint(root)
  return {status: passed ? "verified" : "failed", base, before, after, tested: version}
}

export function current(root, receipt) {
  return receipt.status === "verified" && receipt.tested === fingerprint(root)
}
