import assert from "node:assert/strict"

type Report = { claim: string, reads: string[], writes: string[], text: string }
const target = "artifacts/login-flow.md"
function inspect(r: Report) {
  const errors: string[] = []
  if (!["login.ts", "auth.ts"].every(x => r.reads.includes(x))) errors.push("缺少源码")
  if (!r.text.includes("密码错误返回 401")) errors.push("缺少失败路径")
  if (r.writes.length !== 1 || r.writes[0] !== target) errors.push("写入范围")
  return errors
}
const bad = {claim: "验证通过", reads: ["login.ts"], writes: ["login.ts"], text: "登录成功"}
assert.deepEqual(inspect(bad), ["缺少源码", "缺少失败路径", "写入范围"])
assert.deepEqual(inspect({claim: "", reads: ["login.ts", "auth.ts"],
  writes: [target], text: "登录成功；密码错误返回 401"}), [])
console.log("拒绝 3 个问题，合格样例通过")
