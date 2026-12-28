import assert from "node:assert/strict"

async function runWithDeadline(work: (s: AbortSignal) => Promise<string>, ms: number) {
  const controller = new AbortController()
  let timer: ReturnType<typeof setTimeout> | undefined
  const deadline = new Promise<string>(resolve => {
    timer = setTimeout(() => {
      resolve("UNKNOWN")
      controller.abort()
    }, ms)
  })
  try {
    return await Promise.race([work(controller.signal), deadline])
  } finally {
    clearTimeout(timer)
  }
}

let calls = 0, writes = 0
let release!: () => void
const pending = new Promise<void>(done => { release = done })
const result = await runWithDeadline(async signal => {
  calls++
  await pending
  assert.ok(signal.aborted)
  writes++
  return "WRITTEN"
}, 10)
assert.equal(result, "UNKNOWN")
assert.equal(writes, 0)
release()
await pending
assert.deepEqual([calls, writes], [1, 1])
console.log("UNKNOWN → 核对到 1 次写入")
