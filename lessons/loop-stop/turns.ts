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
const count = (events: string[], kind: string) => events.filter(e => e === kind).length
assert.equal(count(together, "agent_start"), 1)
assert.equal(count(together, "turn_end"), 2)
assert.equal(count(separate, "turn_end"), 3)
for (const [label, events] of [["同轮读取", together], ["分轮读取", separate]] as const) {
  assert.equal(count(events, "agent_start"), 1)
  assert.equal(count(events, "agent_end"), 1)
  assert.equal(count(events, "tool_execution_start"), 2)
  assert.equal(count(events, "tool_execution_end"), 2)
  assert.equal(count(events, "tool_result"), 2)
  console.log(label, events.join(" → "))
  console.log(label, count(events, "turn_end"), "轮，工具执行", count(events, "tool_execution_end"), "次")
}
console.log("1 次 Run，2 轮，2 次工具执行")
