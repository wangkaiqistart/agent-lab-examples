import assert from "node:assert/strict"

const checkpoint = JSON.stringify({
  run: "R1", state: "waiting_approval", patch: "<", base: "v1", left: 1
})
const ledger = new Map<string, string>()
let writes = 0
function resume(raw: string, current: string, approved?: string) {
  let s
  try { s = JSON.parse(raw) } catch { return "invalid" }
  if (!s || typeof s !== "object" || Array.isArray(s)) return "invalid"
  if (![s.run, s.base, s.patch].every(x => typeof x === "string" && x.trim())) return "invalid"
  if (s.state !== "waiting_approval" || !Number.isSafeInteger(s.left) || s.left < 0) return "invalid"
  const key = JSON.stringify([s.run, s.base, s.patch])
  const writtenVersion = ledger.get(key)
  if (writtenVersion) return current === writtenVersion ? "recovered" : "review"
  if (approved !== key) return "pending"
  if (current !== s.base) return "conflict"
  if (s.left < 1) return "stop"
  s.left--
  writes++
  ledger.set(key, "v2")
  return "written"
}
const approval = JSON.stringify(["R1", "v1", "<"])
for (const left of [undefined, null, -1, "1", 0.5, false, Number.MAX_SAFE_INTEGER + 1]) {
  const damaged = JSON.stringify({...JSON.parse(checkpoint), left})
  assert.equal(resume(damaged, "v1", approval), "invalid")
}
assert.equal(resume("{", "v1", approval), "invalid")
for (const field of ["run", "base", "patch", "state"]) {
  const damaged = {...JSON.parse(checkpoint), [field]: " "}
  assert.equal(resume(JSON.stringify(damaged), "v1", approval), "invalid")
}
assert.equal(resume(checkpoint.replace("waiting_approval", "cancelled"), "v1", approval), "invalid")
assert.equal(resume(checkpoint.replace("<", "<="), "v1", approval), "pending")
assert.equal(resume(JSON.stringify({...JSON.parse(checkpoint), left: 0}), "v1", approval), "stop")
assert.equal(resume(checkpoint, "v1"), "pending")
assert.equal(resume(checkpoint, "v2", approval), "conflict")
assert.equal(writes, 0)
assert.equal(resume(checkpoint, "v1", approval), "written")
assert.equal(resume(checkpoint, "v2", approval), "recovered")
assert.equal(resume(checkpoint, "v3", approval), "review")
assert.equal(writes, 1)
console.log("历史回执 v2，当前 v3，先复核文件")
console.log("等待审批 → 版本冲突 → 写入一次 → 复用回执")
