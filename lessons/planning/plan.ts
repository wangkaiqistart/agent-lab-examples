import assert from "node:assert/strict"

type Proof = {id: string, step: string, version: number, ok: boolean}
const steps = ["reproduce", "patch", "verify"]
let version = 1
const facts: Proof[] = [{id: "old", step: "verify", version, ok: true}]

function record(id: string, step: string, ok: boolean) {
  if (facts.some(e => e.id === id)) throw Error("证据编号重复")
  if (steps[0] !== step) return false
  facts.push({id, step, version, ok})
  return true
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

assert.equal(record("early", "patch", true), false)
assert.equal(complete("patch", "early"), false)
record("bug", "reproduce", true)
assert.ok(complete("reproduce", "bug"))
assert.equal(complete("patch", "early"), false)
assert.ok(record("write", "patch", true))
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
