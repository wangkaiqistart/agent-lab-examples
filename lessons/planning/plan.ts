import assert from "node:assert/strict"

type Proof = {id: string, step: string, version: number, ok: boolean}
const steps = ["reproduce", "patch", "verify"]
const facts: Proof[] = []
let version = 1

function record(id: string, step: string, ok: boolean) {
  if (facts.some(e => e.id === id)) throw Error("证据编号重复")
  facts.push({id, step, version, ok})
}
function complete(step: string, id: string) {
  if (steps[0] !== step) return false
  // 每步只验一个范围。多个范围要分别取最近结果。
  const latest = facts.findLast(e => e.step === step && e.version === version)
  if (!latest?.ok || latest.id !== id) return false
  if (step === "patch") version++
  steps.shift()
  return true
}

record("write", "patch", true)
record("old", "verify", true)
assert.equal(complete("patch", "write"), false)
record("bug", "reproduce", true)
assert.ok(complete("reproduce", "bug"))
assert.ok(complete("patch", "write"))
assert.equal(complete("verify", "old"), false)
assert.equal(complete("verify", "missing"), false)
record("first", "verify", true)
record("retry", "verify", false)
assert.equal(complete("verify", "first"), false)
assert.equal(complete("verify", "retry"), false)
assert.deepEqual(steps, ["verify"])
record("new", "verify", true)
assert.ok(complete("verify", "new"))
assert.equal(steps.length, 0)
console.log("拒绝跳步和旧证据，复测后待办为 0")
