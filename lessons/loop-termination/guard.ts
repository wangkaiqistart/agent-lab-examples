import assert from "node:assert/strict"

type Json = string | number | boolean | null | Json[] | { [key: string]: Json }
function canonical(value: Json): Json {
  if (Array.isArray(value)) return value.map(canonical)
  if (value === null || typeof value !== "object") return value
  return Object.fromEntries(Object.keys(value).sort().map(k => [k, canonical(value[k])]))
}
function startRun() {
  const counts = new Map<string, number>()
  let executed = 0
  function invoke(tool: string, args: Json) {
    const key = JSON.stringify([tool, canonical(args)])
    const n = (counts.get(key) ?? 0) + 1
    counts.set(key, n)
    if (n >= 3) return "REPEATED"
    executed++
    return "OK"
  }
  return { invoke, executed: () => executed }
}

const first = startRun()
const status = ["login", "session", "login", "login"].map((q, i) =>
  first.invoke("search", { filters: i % 2 ? {q, limit: 5} : {limit: 5, q} }))
assert.deepEqual(status, ["OK", "OK", "OK", "REPEATED"])
assert.equal(first.executed(), 3)
assert.notDeepEqual(canonical([1, 2]), canonical([2, 1]))

const second = startRun()
assert.equal(second.invoke("search", {filters: {q: "login", limit: 5}}), "OK")
assert.equal(second.executed(), 1)
assert.equal(first.executed(), 3)
console.log("新 Run 首次搜索 login 通过")
console.log("请求 4 次，执行 3 次，最后一次被拦截")
