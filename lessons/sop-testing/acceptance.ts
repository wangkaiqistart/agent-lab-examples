import assert from "node:assert/strict"

type Evidence = { read: string[], written?: string }
function complete(e: Evidence) {
  return ["login.ts", "auth.ts"].every(x => e.read.includes(x)) &&
    e.written === "artifacts/login-flow.md"
}
const written = "artifacts/login-flow.md"
assert.equal(complete({read: ["login.ts"], written}), false)
assert.equal(complete({read: ["login.ts", "auth.ts"]}), false)
assert.equal(complete({read: ["login.ts", "login.ts"], written}), false)
assert.equal(complete({read: ["login.ts", "auth.ts"], written: "other.md"}), false)
assert.equal(complete({read: ["login.ts", "auth.ts"], written}), true)

let called = 0
const counts = new Map<string, number>()
function execute(action: string) {
  const n = (counts.get(action) ?? 0) + 1
  counts.set(action, n)
  if (n >= 3) return "blocked"
  called++
  return "ok"
}
assert.deepEqual(Array(3).fill("search:login").map(execute), ["ok", "ok", "blocked"])
assert.equal(called, 2)
console.log("缺项、回执、交付和拦截四项通过")
