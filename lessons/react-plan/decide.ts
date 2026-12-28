import assert from "node:assert/strict"

type Observation = { delegatedTo?: string; localQuery?: boolean }
function decide(observation: Observation) {
  if (observation.delegatedTo) return "read " + observation.delegatedTo
  if (observation.localQuery) return "inspect passwordMismatch here"
  return "read auth-service.ts"
}
const plan = ["复现", "定位", "修改", "验证"]
const paths = [{ delegatedTo: "user-repository.ts" }, { localQuery: true }]
const next = paths.map(o => ({ stage: plan[1], action: decide(o) }))
assert.equal(next[0].stage, next[1].stage)
assert.equal(next[0].action, "read user-repository.ts")
assert.equal(next[1].action, "inspect passwordMismatch here")
assert.equal(decide({}), "read auth-service.ts")
console.log("读用户仓库 / 查当前失败分支")
