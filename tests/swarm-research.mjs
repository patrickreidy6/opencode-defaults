// Run the exact command snippet with local stand-ins for OpenCode's Code Mode globals.
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"

const command = readFileSync(new URL("../global/commands/swarm-research.md", import.meta.url), "utf8")
const script = command.split("```js")[1].split("```")[0]
const AsyncFunction = (async () => {}).constructor
const run = new AsyncFunction("question", "angles", "tools", "agent", script)
const opus = "claude-agent/claude-opus-5-6"
const astra = "openai/gpt-6.3-astra"
const expected = [opus+"#low", astra+"#low", astra+"#medium", astra+"#xhigh", opus+"#high", astra+"#high"]
const catalog = [
  {id: opus, variants: ["low", "high"], status: "active"},
  {id: astra, variants: ["low", "medium", "high", "xhigh"], status: "active"}
]
const angles = [25, 20, 5].map((size, group) => Array.from({length: size}, (_, n) => group + "/" + n))

function fixture(models = catalog, fail = "") {
  const calls = []
  let active = 0, peak = 0
  const tools = {opencode: {models: async ({provider, query}) => ({
    providers: [{models: models.filter(m => m.id === provider + "/" + query)}]
  })}}
  async function agent(prompt, options) {
    const {agent, label, retries} = options
    assert.equal(agent, label.endsWith("Experiment") ? "swarm-experiment" : "swarm-scout")
    assert.equal(retries, 0)
    peak = Math.max(peak, ++active)
    calls.push({...options, prompt})
    await Promise.resolve()
    active--
    if (label === fail) throw Error("provider limited")
    return label.startsWith("Check ") ? "OK" : "report-" + label
  }
  return {calls, peak: () => peak, invoke: (q = "public topic", groups = angles) => run(q, groups, tools, agent)}
}

const full = fixture()
const result = await full.invoke()
assert.equal(full.peak(), 10)
assert.equal(full.calls.length, 53)
assert.equal(result.completed, 50)
for (let i = 0; i < 50; i += 10) {
  assert.deepEqual(full.calls.slice(i, i+10).map(c => c.model),
    [...Array(5).fill(expected[0]), ...Array(4).fill(expected[1]), expected[2]])
}
assert.deepEqual(full.calls.slice(50).map(c => c.model), expected.slice(3))
for (const call of full.calls.slice(0, 50)) assert.ok(full.calls[50].prompt.includes("report-" + call.label))
assert.ok(full.calls[51].prompt.includes(result.synthesis))
assert.ok(full.calls[52].prompt.includes(result.challenge))
assert.ok(full.calls[52].prompt.includes(result.synthesis))
assert.ok(!JSON.stringify(result).includes("report-Mass"))

const check = fixture()
assert.deepEqual((await check.invoke("--check", [])).verified, expected)
assert.equal(check.calls.length, 6)
const invalid = fixture()
await assert.rejects(invalid.invoke("topic", [[], [], []]), /count/)
await assert.rejects(invalid.invoke("topic", [Array(25).fill("same"), ...angles.slice(1)]), /duplicate/)
assert.equal(invalid.calls.length, 0)
for (const missing of [{...catalog[0], id: "claude-agent/opus"}, {...catalog[0], variants: ["low"]}]) {
  const f = fixture([missing, catalog[1]])
  await assert.rejects(f.invoke(), /Unavailable/)
  assert.equal(f.calls.length, 0)
}
const interrupted = fixture(catalog, "Technical 16")
const partial = await interrupted.invoke()
assert.equal(interrupted.calls.length, 20)
assert.equal(partial.incomplete, true)
assert.equal(partial.completed.length, 19)
assert.deepEqual(partial.failed.map(f => f.id), [16])
assert.equal(partial.unstarted.length, 30)
const veto = fixture(catalog, "Challenge")
await assert.rejects(veto.invoke(), /provider limited/)
assert.equal(veto.calls.length, 52)
