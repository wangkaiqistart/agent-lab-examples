import assert from "node:assert/strict"

type Evidence = {
  read: string[], write: string[], beforeFailed?: boolean,
  passedAt?: string, current: string
}
function accept(task: "explain" | "repair", e: Evidence) {
  const has = (xs: string[], names: string[]) => names.every(n => xs.includes(n))
  if (task === "explain") {
    return has(e.read, ["route", "service"]) &&
      e.write.length === 1 && e.write[0] === "artifacts/login.md"
  }
  if (typeof e.current !== "string" || !e.current.trim()) return false
  const allowed = ["service", "new.test"]
  return has(e.write, allowed) && e.write.every(n => allowed.includes(n)) &&
      e.beforeFailed === true && e.passedAt === e.current
}
const doc = {read: ["route", "service"], write: ["artifacts/login.md"], current: "v1"}
const fix = {read: ["service"], write: ["service", "new.test"],
  beforeFailed: true, current: "v2", passedAt: "v2"}
assert.ok(accept("explain", doc))
assert.ok(accept("repair", fix))
assert.ok(!accept("explain", {...doc, read: []}))
assert.ok(!accept("repair", {...fix, write: [...fix.write, "old.test"]}))
assert.ok(!accept("repair", {...fix, passedAt: "v1"}))
assert.ok(!accept("repair", {...fix, passedAt: "", current: ""}))
console.log("两种任务通过，四份不合格交付被拦截")
