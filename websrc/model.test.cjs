'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const model = require('./model.js');
const casesPath = process.argv[2] || path.join(__dirname, '../docs/APTO_Midway_Build_EN/technical_appendix/acceptance_cases.json');
const cases = JSON.parse(fs.readFileSync(casesPath, 'utf8'));
const { evaluate, budget, cagr, jump, compareForecasts } = model;

const sandbox = { window: {} };
vm.runInNewContext(fs.readFileSync(require.resolve('./model.js'), 'utf8'), sandbox);
assert.deepEqual(Object.keys(sandbox.window.AptoModel), Object.keys(model));
assert.deepEqual(JSON.parse(JSON.stringify(sandbox.window.AptoModel.evaluate())), evaluate());
assert.deepEqual(evaluate(), evaluate(cases.scenario_defaults));

for (const c of cases.scenario_cases) {
  const scenario = Object.freeze({ ...cases.scenario_defaults, ...c.override });
  for (const input of [scenario, c.override]) {
    if (c.reject) assert.throws(() => evaluate(input), RangeError, c.id);
    else assert.deepEqual(evaluate(input), c.expected, c.id);
  }
}
for (const c of cases.budget_cases) {
  if (c.reject) assert.throws(() => budget(c.allocations, c.budget), RangeError, c.id);
  else assert.equal(budget(c.allocations, c.budget), c.balance, c.id);
}
for (const c of cases.growth_cases) {
  const got = cagr(c.start, c.target, c.years);
  if (c.rate === null) assert.equal(got, null, c.id);
  else assert.ok(Number.isFinite(got) && Math.abs(got - c.rate) < 1e-12, c.id);
}
for (const c of cases.frontier_cases) assert.equal(jump(c), c.jump, c.id);
console.log('PASS fixtures:', cases.scenario_cases.length, 'scenarios,', cases.budget_cases.length,
  'budgets,', cases.growth_cases.length, 'growth rates,', cases.frontier_cases.length, 'frontier events.');

for (const bad of [null, [], 'entry', { held: NaN }, { held: '53' }, { held: 104 },
  { losses: 54 }, { basket: 0 }, { basket: Infinity }, { prevented_exits: false }]) {
  assert.throws(() => evaluate(bad));
}
for (const bad of [null, [], Array(4), [0, 0], [0, 0, 0, 0, 0], [NaN, 0, 0, 0],
  [0, 0, 0, 0.5], [0, '0', 0, 0], [0, 0, false, 0]]) assert.throws(() => budget(bad));
assert.equal(budget([0, 0, 0, 0]), 1000);
assert.throws(() => budget([0, 0, 0, 0], -1));
assert.equal(cagr(100, 0, 3), -1);
assert.equal(cagr(100, -1, 3), null);
assert.equal(jump({ n_positive: 40, direction: 'higher', prior: 1, current: 10 ** 0.10 }), false);
assert.equal(jump({ n_positive: 40, direction: 'lower', prior: 4, current: 0 }), null);
assert.equal(jump({ n_positive: 40, gain_log10: 0.1, direction: 'higher', prior: 2, current: 8 }), false);
assert.equal(jump({ n_positive: 39, gain_log10: 0.2 }), null);

const p1 = Object.freeze({ arm: 'P1', status: 'completed', partial: false, reviewed: true,
  probability: 0, event_id: 'test', snapshot_id: 'snapshot', cutoff: '2026-12-16', settings_hash: 'same' });
const p2 = Object.freeze({ ...p1, arm: 'P2', probability: 0.25 });
assert.equal(compareForecasts(p1, p2), 25);
assert.equal(compareForecasts(p2, p1), 25);
assert.equal(compareForecasts(p1, { ...p2, probability: 0 }), 0);
assert.equal(compareForecasts({ ...p1, probability: 1 }, p2), -75);
const invalidPatches = [{ arm: 'P0' }, { partial: true }, { partial: undefined },
  { reviewed: false }, { status: 'queued' }, { event_id: 'other' }, { cutoff: '2026-11-01' },
  { snapshot_id: 'other' }, { settings_hash: 'changed' }, { mode: 'replay' }, { baseline_hash: 'new' },
  { probability: null }, { probability: NaN }, { probability: '0.5' }, { probability: 25 }, { probability: -1 }];
for (const invalid of [null, p1, ...invalidPatches.map(patch => ({ ...p2, ...patch }))]) {
  assert.equal(compareForecasts(p1, invalid), null);
}
const a = { ...p1, settings_hash: undefined }, b = { ...p2, settings_hash: undefined };
assert.equal(compareForecasts(a, b), null);
assert.equal(compareForecasts({ ...a, settings: { mode: 'x', effort: 2 } },
  { ...b, settings: { effort: 2, mode: 'x' } }), 25);
assert.equal(compareForecasts({ ...a, settings: { mode: 'x' } }, { ...b, settings: { mode: 'y' } }), null);
console.log('PASS browser export, input validation, threshold boundaries and matched forecast guards.');
