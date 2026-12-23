"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const test = require("node:test");
const reference = require("./evaluation/pilot/value.json");

const sandbox = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "web/v8.1/value.js"), "utf8"), sandbox);
const { defaults, calc } = sandbox.window.Value8;

const columns = {
  net: "net_brl",
  roi: "roi",
  cost: "total_incremental_cost_brl",
  hours: "hours_released",
  capacity: "capacity_brl",
  benefit: "realizable_brl",
  payback: "payback_months",
  monthlyNet: "monthly_net_recurring_brl",
};

function compare(actual, expected) {
  for (const [browserKey, pilotKey] of Object.entries(columns)) {
    assert.equal(actual[browserKey], expected[pilotKey], browserKey);
  }
}

for (const [org, profile] of [["bank", "institutional"], ["office", "family_office"]]) {
  const sample = reference.profiles[profile];

  test(`${org} matches v7 at baseline and conservative stress`, () => {
    const raw = defaults(org);
    assert.ok(Object.values(raw).every((value) => typeof value === "string"));
    const result = calc(org, raw);
    assert.equal(result.valid, true);
    compare(result.base, sample.alternatives.build.base);
    compare(result.custom, sample.alternatives.build.base);
    compare(result.conservative, sample.alternatives.build.conservative);
    assert.equal(result.downsideLimit, sample.profile.downside_limit_brl);
    assert.equal(result.canExpand, org === "bank");
    assert.equal(result.gates.downside, org === "bank");
    assert.deepEqual(defaults(org), raw);
  });

  test(`${org} matches v7 on zero adoption, zero costs and negative time savings`, () => {
    const variants = {
      zero_adoption: { adoption: "0" },
      zero_cost: { initial: "0", monthly: "0" },
      negative_gain: { minutes: "-10" },
      zero_conversion: { conversion: "0" },
    };
    for (const [name, overrides] of Object.entries(variants)) {
      const result = calc(org, { ...defaults(org), ...overrides });
      assert.equal(result.valid, true);
      compare(result.custom, sample.extremes[name]);
      assert.equal(result.canExpand, name === "zero_cost");
    }
  });
}

test("decimal comma, decimal point and negative gains produce consistent outcomes", () => {
  const scenario = { ...defaults("bank"), volume: "1", adoption: "100", minutes: "-1,25", hourly: "100", initial: "0", monthly: "0", conversion: "0" };
  const result = calc("bank", scenario);
  assert.equal(result.valid, true);
  assert.equal(result.custom.hours, -0.25);
  assert.equal(result.custom.cost, 0);
  assert.equal(result.custom.benefit, -25);
  assert.equal(result.custom.net, -25);
  assert.equal(result.custom.roi, null);
  assert.equal(result.custom.payback, null);
  assert.equal(result.canExpand, false);
  const equivalent = calc("bank", { ...scenario, minutes: "-1.25" });
  assert.deepEqual(equivalent, result);
});

test("invalid fields expose keys and exclude stale custom results", () => {
  const variants = [
    ["volume", ""], ["volume", "  "], ["volume", "1,5"], ["volume", "100001"],
    ["volume", "1e3"], ["volume", "1,000"], ["adoption", "100.01"], ["adoption", "-1"],
    ["minutes", "-480.01"], ["minutes", "35.01"], ["minutes", "35.001"],
    ["hourly", "Infinity"], ["hourly", 70], ["conversion", "NaN"],
    ["initial", "5000000.01"], ["monthly", "1000000.01"], ["monthly", undefined],
  ];
  for (const [key, value] of variants) {
    const result = calc("office", { ...defaults("office"), [key]: value });
    assert.equal(result.valid, false, String(value));
    assert.equal(result.canExpand, false);
    assert.equal(result.custom, null);
    assert.equal(result.conservative, null);
    assert.deepEqual(Array.from(result.errors), [key]);
    assert.equal(result.base.net, 2430);
  }
});

test("custom stress follows edits and floors adoption and conversion at zero", () => {
  const result = calc("office", { ...defaults("office"), volume: "103", adoption: "12", minutes: "6", conversion: "8" });
  assert.equal(result.assumptions.volume, 103);
  assert.equal(result.conservativeAssumptions.volume, 77);
  assert.equal(result.conservativeAssumptions.adoption, 0);
  assert.equal(result.conservativeAssumptions.minutes, 1);
  assert.equal(result.conservativeAssumptions.conversion, 0);
  assert.equal(result.conservative.cost, result.custom.cost);
  assert.equal(result.conservative.net, -10800);
});

test("break-even at 12 months counts and zero cost has undefined ROI", () => {
  const scenario = {
    volume: "10", adoption: "100", minutes: "6", hourly: "100", initial: "1200", monthly: "0", conversion: "100",
  };
  const result = calc("office", scenario);
  assert.equal(result.custom.net, 0);
  assert.equal(result.custom.payback, 12);
  assert.equal(result.canExpand, true);
  const tooLate = calc("office", { ...scenario, initial: "1200.01" });
  assert.equal(tooLate.gates.payback, false);
  assert.equal(tooLate.canExpand, false);
  const zero = calc("office", { ...scenario, initial: "0", adoption: "0" });
  assert.equal(zero.custom.roi, null);
  assert.equal(zero.custom.payback, 0);
});

test("zero cost never qualifies without a realizable benefit", () => {
  for (const key of ["adoption", "volume", "hourly", "minutes", "conversion"]) {
    const result = calc("office", { ...defaults("office"), initial: "0", monthly: "0", [key]: "0" });
    assert.equal(result.valid, true);
    assert.equal(result.custom.benefit, 0, key);
    assert.equal(result.custom.net, 0, key);
    assert.equal(result.gates.benefit, false, key);
    assert.equal(result.canExpand, false, key);
  }
});
