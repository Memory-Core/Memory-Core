// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict"
import fs from "node:fs"
import { syncBuiltinESMExports } from "node:module"

// Scope the fixture to this one module import. No on-disk prompts or user data.
async function loadPlugin() {
  const read = fs.readFileSync
  const fixture = new URL("../../adapters/dsh/prompts.json", import.meta.url)
  try {
    fs.readFileSync = (file,...args) => file?.href === fixture.href
      ? JSON.stringify({review:"Synthetic review for offline tests."})
      : read(file,...args)
    syncBuiltinESMExports()
    return await import("../../adapters/dsh/plugin.mjs")
  } finally {
    fs.readFileSync = read
    syncBuiltinESMExports()
  }
}
const {original,apply} = await loadPlugin()

function event(kind) {
  const data = {id: "demo-1", source: {kind}, content: [
    {type:"text", text:"Friday"}, {type:"file",name:"ignored"}, {type:"text",text:"周五"}
  ]}
  return {time:0, type:"user/message", data}
}
assert.deepEqual(original(event("user")), {
  time:"1970-01-01T00:00:00.000Z", role:"user", id:"demo-1", text:"Friday\n周五"
})
assert.equal(original(event("model")), undefined)
assert.equal(original(event("memory-core-watermark")), undefined)
assert.equal(original({type:"assistant/message",time:0,data:{message:event("model").data}}).role,"assistant")
assert.equal(original({type:"turn/start",data:{}}), undefined)
// Exercise the real host callback without a product install or any child process.
import childProcess from "node:child_process"
let reviewEnabled = false

const previous = childProcess.execFile
const requests = []
try {
  childProcess.execFile = (program, args, options, done) => {
    assert.equal(program, "mock-only")
    const [, , role, op] = args
    assert.equal(role, "demo")
    return {stdin: {on() {}, end(payload) {
      const request = JSON.parse(payload)
      requests.push([op, request.args])
      if (op === "tools") return done(null, JSON.stringify(reviewEnabled ? [{name:"prepare"}] : []), "")
      if (op === "pressure_policy") return done(null, "{}", "")
      assert.equal(op, "opening")
      return done(null, JSON.stringify("Checks stay on Friday."), "")
    }}}
  }
  syncBuiltinESMExports()
  const callbacks = new Map()
  await apply({on(name, cb) {callbacks.set(name, cb)}, effect(init) {init()}},
    {role:"demo", python:"mock-only"})
  const call = callbacks.get("agent/pre-step")
  const agent = {session:{id:"synthetic"}}
  const signal = new AbortController().signal
  const incoming = {kind:"ok",messages:[event("user").data]}
  const result = await call({agent, step:1, signal}, async()=>incoming)
  assert.equal(incoming.messages.length,1)
  assert.equal(result.messages.length,2)
  assert.equal(result.messages[1].content[0].text,"Checks stay on Friday.")
  assert.notEqual(result.messages[1].source.kind,"user")
  assert.equal(await call({agent,step:2,signal},async()=>incoming),incoming)
  const robot = {kind:"ok", messages:[event("tool").data]}
  assert.equal(await call({agent,step:1,signal},async()=>robot),robot)
  assert.deepEqual(requests,[["tools",{}],["opening",{query:"Friday\n周五"}]])
  reviewEnabled = true
  const hooks = [], sections = [], tools = []
  await apply({
    on(name, cb){ assert.equal(typeof cb,"function"); hooks.push(name) },
    effect(init){ init() },
    tools:{register(spec){ tools.push(spec.name) }},
    systemPrompt:{section(s){ sections.push(s.text) }}
  }, {role:"demo",python:"mock-only",idle:true,watermark:true})
  assert.ok(hooks.includes("session/event"))
  assert.ok(hooks.includes("agent/turn-stopping"))
  assert.equal(hooks.filter(x=>x==="agent/pre-step").length,2)
  assert.deepEqual(tools,["memory_prepare"])
  assert.deepEqual(sections,["Synthetic review for offline tests."])
  assert.deepEqual(requests.slice(2),[["tools",{}],["pressure_policy",{}]])
} finally {
  childProcess.execFile = previous
  syncBuiltinESMExports()
}
console.log("DSH: event mapping, pre-step and review/idle hook registration passed with synthetic inputs.")
