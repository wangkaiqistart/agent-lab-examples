import assert from "node:assert/strict"

const files = new Map([["login.ts", "登录路由"], ["auth.ts", "密码错误返回 401"]])
const output = new Map<string, string>()
const target = "artifacts/login-flow.md"
const seen = new Map<string, string>()
const replies = ["login.ts", "finish", "auth.ts", "write", "finish"]
let followUps = 0, done = false

for (const action of replies) {
  if (action === "finish") {
    if (seen.size === 2 && output.has(target)) {
      done = true
      break
    }
    followUps++
  } else if (action === "write") {
    output.set(target, [...seen.values()].join(" → "))
  } else {
    const content = files.get(action)
    if (!content) throw new Error("未授权的文件")
    seen.set(action, content)
  }
}
assert.ok(done)
assert.equal(followUps, 1)
assert.equal(output.get(target), "登录路由 → 密码错误返回 401")
console.log("补充 1 次，生成 " + output.get(target))
