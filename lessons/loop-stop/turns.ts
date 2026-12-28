import assert from "node:assert/strict"

function replay(turns: string[][]) {
  const events = ["agent_start"]
  for (const calls of turns) {
    events.push("turn_start", "assistant")
    for (const path of calls) {
      events.push("tool_execution_start", path, "tool_execution_end", "tool_result")
    }
    events.push("turn_end")
  }
  events.push("agent_end")
  return events
}
const together = replay([["login.ts", "auth-service.ts"], []])
const separate = replay([["login.ts"], ["auth-service.ts"], []])
const triple = replay([["login.ts", "auth-service.ts", "user-repository.ts"]])
const count = (events: string[], kind: string) => events.filter(e => e === kind).length
assert.deepEqual(together, [
  "agent_start", "turn_start", "assistant",
  "tool_execution_start", "login.ts", "tool_execution_end", "tool_result",
  "tool_execution_start", "auth-service.ts", "tool_execution_end", "tool_result",
  "turn_end", "turn_start", "assistant", "turn_end", "agent_end",
])
assert.equal(count(triple, "turn_end"), 1)
assert.equal(count(triple, "tool_result"), 3)
console.log("单轮片段", triple.slice(1, -1).join(" → "))
assert.equal(count(together, "turn_end"), 2)
assert.equal(count(separate, "turn_end"), 3)
for (const [label, events] of [["同轮读取", together], ["分轮读取", separate]] as const) {
  assert.equal(count(events, "agent_start"), 1)
  assert.equal(count(events, "agent_end"), 1)
  assert.equal(count(events, "tool_execution_start"), 2)
  assert.equal(count(events, "tool_execution_end"), 2)
  assert.equal(count(events, "tool_result"), 2)
  for (const [i, event] of events.entries()) {
    if (event === "tool_execution_end") assert.equal(events[i + 1], "tool_result")
  }
  console.log(label, events.join(" → "))
  console.log(label, count(events, "turn_end"), "轮，工具执行", count(events, "tool_execution_end"), "次")
}
console.log("1 次 Run，2 轮，2 次工具执行")
