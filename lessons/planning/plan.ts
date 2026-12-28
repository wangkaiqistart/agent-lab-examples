import assert from "node:assert/strict"

type Proof = {step: string, version: number, ok: boolean}
const steps = ["reproduce", "patch", "verify"]
const facts = new Map<string, Proof>()
let version = 1
function complete(step: string, id: string) {
  const proof = facts.get(id)
  if (!proof?.ok || proof.step !== step || proof.version !== version) return false
  if (step !== steps[0]) return false
  if (step === "patch") version++
  steps.shift()
  return true
}
facts.set("bug", {step: "reproduce", version: 1, ok: true})
facts.set("write", {step: "patch", version: 1, ok: true})
facts.set("old", {step: "verify", version: 1, ok: true})
assert.equal(complete("patch", "write"), false)
assert.equal(complete("reproduce", "bug"), true)
assert.equal(complete("patch", "write"), true)
assert.equal(complete("verify", "old"), false)
assert.equal(complete("verify", "missing"), false)
assert.deepEqual(steps, ["verify"])
facts.set("new", {step: "verify", version: 2, ok: true})
assert.ok(complete("verify", "new"))
assert.equal(steps.length, 0)
console.log("拒绝跳步和旧证据，复测后待办为 0")
