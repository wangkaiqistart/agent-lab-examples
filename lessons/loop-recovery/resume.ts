import {mkdtempSync, readFileSync, writeFileSync, rmSync} from "node:fs"
import {tmpdir} from "node:os"
import {join} from "node:path"
import assert from "node:assert/strict"

const dir = mkdtempSync(join(tmpdir(), "resume-"))
const file = join(dir, "login-flow.md")
const signal = new AbortController()
type State = "PENDING" | "DONE" | "CONFLICT"
let state: State = "PENDING"
let writes = 0
function resume() {
  try {
    if (readFileSync(file, "utf8") !== "密码错误返回 401") {
      state = "CONFLICT"
      return state
    }
  } catch (error: unknown) {
    if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error
    writeFileSync(file, "密码错误返回 401", {flag: "wx"})
    writes++
  }
  state = "DONE"
  return state
}
try {
  writeFileSync(file, "密码错误返回 401", {flag: "wx"})
  writes++
  signal.abort()
  if (!signal.signal.aborted) state = "DONE"
  assert.equal(state, "PENDING")
  assert.equal(resume(), "DONE")
  assert.equal(state, "DONE")
  assert.equal(writes, 1)
  writeFileSync(file, "维护者的新说明")
  assert.equal(resume(), "CONFLICT")
  assert.equal(state, "CONFLICT")
  assert.equal(writes, 1)
  assert.equal(readFileSync(file, "utf8"), "维护者的新说明")
  console.log("补记完成，写入仍为 1 次")
} finally {
  rmSync(dir, {recursive: true, force: true})
}
