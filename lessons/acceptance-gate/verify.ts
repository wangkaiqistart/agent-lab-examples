import assert from "node:assert/strict"
import {createHash} from "node:crypto"

let code = "now <= expiry"
const digest = () => createHash("sha256").update(code).digest("hex")
type Check = {before: string, after: string, status: string}
const latest = new Map<string, Check>()
function run(scope: string, status = "passed", change?: string) {
  const before = digest()
  if (change !== undefined) code = change
  latest.set(scope, {before, after: digest(), status})
}
function ready() {
  const current = digest()
  return ["boundary", "regression"].every(scope => {
    const r = latest.get(scope)
    return r?.status === "passed" && r.before === current && r.after === current
  })
}
run("boundary", "passed", "")
run("regression")
assert.equal(ready(), false) // 测试中清空文件也算改动。
code = "now <= expiry"
run("boundary")
run("regression")
code = "now < expiry"
assert.equal(ready(), false)
run("boundary", "passed", "now < expiry // v2")
run("regression")
assert.equal(ready(), false)
run("boundary")
assert.equal(ready(), true)

run("boundary", "failed")
assert.equal(ready(), false)
run("boundary")
assert.equal(ready(), true)

run("boundary", "cancelled")
assert.equal(ready(), false)
run("boundary")
assert.equal(ready(), true)
console.log("过期、漂移、取消均拒绝，同版两项通过")
