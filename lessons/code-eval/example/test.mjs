import assert from "node:assert/strict"
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import test from "node:test"
import { fixture, explain, repair, current } from "./workspace.mjs"

function sample(t) {
  const root = fixture()
  t.after(() => rmSync(root, {recursive: true, force: true}))
  return root
}

test("未获准时不生成文档，也不追加测试", t => {
  const root = sample(t)
  const source = readFileSync(join(root, "session.mjs"))
  assert.equal(explain(root, "false"), "waiting")
  assert.equal(repair(root, false).status, "waiting")
  assert.equal(existsSync(join(root, "login.md")), false)
  assert.equal(existsSync(join(root, "tests/generated/end.mjs")), false)
  assert.deepEqual(readFileSync(join(root, "session.mjs")), source)
})

// 本例前两行是标题和结论，余下每行都必须与对应的源码一致。
function verifyQuotes(root, report) {
  const expected = [["route.mjs", 2], ["session.mjs", 1]].map(([file, line]) => {
    const source = readFileSync(join(root, file), "utf8").split("\n")
    return file + ":" + line + " " + source[line - 1]
  })
  assert.deepEqual(report.split("\n").slice(2).sort(), expected.sort())
}

test("登录说明能逐行查证，重复执行不会覆盖", t => {
  const root = sample(t)
  assert.equal(explain(root, true), "written")
  const report = readFileSync(join(root, "login.md"), "utf8")
  verifyQuotes(root, report)
  assert.match(report, /20 仍有效/)
  assert.throws(() => explain(root, true), {code: "EEXIST"})
  assert.equal(readFileSync(join(root, "login.md"), "utf8"), report)
})

test("引用缺行、重复或夹带错引都不能通过", t => {
  const root = sample(t)
  explain(root, true)
  const report = readFileSync(join(root, "login.md"), "utf8")
  const lines = report.split("\n")
  for (const edited of [
    lines.slice(0, -1).join("\n"),
    report + "\n" + lines[2],
    report + "\nsession.mjs:1 export const active = () => true",
    report.replace("session.mjs:1 ", "session.mjs:2 ")
  ]) {
    assert.throws(() => verifyQuotes(root, edited), {code: "ERR_ASSERTION"})
  }
})

test("旧断言通过，新增用例先失败，修复后两组都通过", t => {
  const root = sample(t)
  const base = join(root, "tests/base.mjs")
  const original = readFileSync(base)
  const result = repair(root, true)
  assert.deepEqual([result.base.code, result.before.code], [0, 1])
  assert.match(result.before.log, /ERR_ASSERTION/)
  assert.deepEqual(result.after.map(row => row.code), [0, 0])
  assert.deepEqual(readFileSync(base), original)
  assert.equal(current(root, result), true)
  explain(root, true)
  assert.match(readFileSync(join(root, "login.md"), "utf8"), /20 已失效/)
  writeFileSync(base, "")
  assert.equal(current(root, result), false)
})

test("测试内容已被修改，不能据此修改源码", t => {
  const root = sample(t)
  const path = join(root, "session.mjs")
  const before = readFileSync(path)
  writeFileSync(join(root, "tests/base.mjs"), "")
  assert.throws(() => repair(root, true), /偏离样本/)
  assert.deepEqual(readFileSync(path), before)
})
