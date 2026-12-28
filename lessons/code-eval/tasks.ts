import assert from "node:assert/strict"

type Evidence = {
  read: string[], write: string[],
  newCaseFailed?: boolean, allPassed?: boolean,
  passedAt?: string, current?: string
}

function accept(task: string, e: Evidence): boolean {
  if (!Array.isArray(e?.read) || !Array.isArray(e?.write)) return false
  const hasRead = (name: string) => e.read.includes(name)
  if (task === "explain") {
    return hasRead("route") && hasRead("service") &&
      e.write.length === 1 && e.write[0] === "artifacts/login.md"
  }
  if (task !== "repair" || !hasRead("service")) return false
  // 比较版本前先确认版本已记录。两个空串相等不能说明跑过回归。
  if (typeof e.current !== "string" || !e.current.trim()) return false
  return e.write.length === 2 && e.write.includes("service") &&
    e.write.includes("new.test") && e.newCaseFailed === true &&
    e.allPassed === true && e.passedAt === e.current
}

const doc = {read: ["route", "service"], write: ["artifacts/login.md"]}
const fix = {read: ["service"], write: ["service", "new.test"],
  newCaseFailed: true, allPassed: true, current: "v2", passedAt: "v2"}
assert.ok(accept("explain", doc))
assert.ok(accept("repair", fix))
const rejected = [
  accept("explain", {...doc, read: []}),
  accept("repair", {...fix, write: [...fix.write, "old.test"]}),
  accept("repair", {...fix, passedAt: "v1"}),
  accept("repair", {...fix, passedAt: "", current: ""})
]
assert.deepEqual(rejected, [false, false, false, false])
console.log("两种任务通过，四份不合格交付被拦截")
