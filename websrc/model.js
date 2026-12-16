/* APTO booth arithmetic. Use normalized, reviewed data for forecast comparisons. */
(function () {
  'use strict';

  // Mirror the versioned acceptance fixture so the standalone page needs no file access.
  const defaults = Object.freeze({
    basket: 103, held: 53, rival_final: 69, losses: 4,
    reference_entries: 6, extra_entries: 0, prevented_exits: 0
  });
  const nonnegative = x => Number.isSafeInteger(x) && x >= 0;
  const isRecord = x => x !== null && typeof x === 'object' && !Array.isArray(x);

  function evaluate(input = {}) {
    if (!isRecord(input)) throw new TypeError('Expected a scenario object.');
    const s = { ...defaults, ...input };
    for (const key of Object.keys(defaults)) {
      if (!nonnegative(s[key])) throw new RangeError(key + ' must be a nonnegative integer.');
    }
    if (!s.basket || s.held > s.basket || s.rival_final > s.basket) {
      throw new RangeError('Country counts must fit within a nonempty basket.');
    }
    if (s.losses > s.held) throw new RangeError('Losses exceed initial holdings.');
    if (s.prevented_exits > s.losses) throw new RangeError('Prevented exits exceed baseline losses.');
    const entries = s.reference_entries + s.extra_entries;
    if (entries > s.basket - s.held) throw new RangeError('Entries exceed initially unheld goods.');
    const retained = s.held - s.losses + s.prevented_exits;
    const total = retained + entries;
    const target = s.rival_final === s.basket ? null : s.rival_final + 1;
    return {
      retained, new: entries, total, rival: s.rival_final, lead_target: target,
      need_to_tie: Math.max(0, s.rival_final - total),
      need_to_lead: target === null ? null : Math.max(0, target - total)
    };
  }

  // All four allocations and the spending limit use integer USD millions.
  function budget(allocations, limit = 1000) {
    if (!Array.isArray(allocations) || allocations.length !== 4) {
      throw new TypeError('Provide exactly four allocations.');
    }
    if (!nonnegative(limit)) throw new RangeError('Invalid spending limit.');
    let remaining = limit;
    for (const amount of allocations) {
      if (!nonnegative(amount)) throw new RangeError('Use whole, nonnegative USD millions.');
      if (amount > remaining) throw new RangeError('Allocations exceed the budget.');
      remaining -= amount;
    }
    return remaining;
  }

  function cagr(start, target, years) {
    if (![start, target, years].every(Number.isFinite) || start <= 0 || target < 0 || years <= 0) {
      return null;
    }
    const rate = (target / start) ** (1 / years) - 1;
    return Number.isFinite(rate) ? rate : null;
  }

  // The caller verifies the capability has at least eight eligible years.
  // A missing or unsupported observation is unscored, not a failed jump.
  function jump(input) {
    if (!isRecord(input)) return null;
    const { direction, prior, current, n_positive, gain_log10 } = input;
    if (!nonnegative(n_positive) || n_positive < 40) return null;
    if (gain_log10 !== undefined) {
      return Number.isFinite(gain_log10) ? gain_log10 > 0.10 : null;
    }
    if (!Number.isFinite(prior) || !Number.isFinite(current) || prior <= 0 || current <= 0) return null;
    // Compare the unrounded ratio to avoid log roundoff at equality.
    if (direction === 'higher') return current / prior > 10 ** 0.10;
    if (direction === 'lower') return prior / current > 10 ** 0.10;
    return null;
  }

  const text = x => typeof x === 'string' && x.trim() !== '';
  function sameSettings(a, b) {
    if (a === b) return typeof a === 'boolean' || text(a) || Number.isFinite(a) || a === null;
    if (Array.isArray(a) && Array.isArray(b)) {
      return a.length === b.length && a.every((v, i) => sameSettings(v, b[i]));
    }
    if (!isRecord(a) || !isRecord(b)) return false;
    const keys = Object.keys(a);
    return keys.length === Object.keys(b).length &&
      keys.every(k => Object.prototype.hasOwnProperty.call(b, k) && sameSettings(a[k], b[k]));
  }

  // Inputs are already normalized by the trusted import layer. It verifies
  // receipts, versions, timestamps, units, baseline notes and release approval.
  // Returns signed P2 minus P1 in percentage points, or null when incomparable.
  function compareForecasts(a, b) {
    const reviewed = x => isRecord(x) && x.reviewed === true &&
      x.status === 'completed' && x.partial === false &&
      Number.isFinite(x.probability) && x.probability >= 0 && x.probability <= 1;
    if (!reviewed(a) || !reviewed(b)) return null;
    const [p1, p2] = a.arm === 'P1' ? [a, b] : [b, a];
    if (p1.arm !== 'P1' || p2.arm !== 'P2') return null;
    for (const key of ['event_id', 'snapshot_id', 'cutoff']) {
      if (!text(p1[key]) || p1[key] !== p2[key]) return null;
    }
    for (const key of ['mode', 'rule_version', 'baseline_hash', 'replicate']) {
      if (p1[key] !== p2[key]) return null;
    }
    if (p1.settings_hash !== undefined || p2.settings_hash !== undefined) {
      if (!text(p1.settings_hash) || p1.settings_hash !== p2.settings_hash) return null;
    } else if (!isRecord(p1.settings) || !Object.keys(p1.settings).length) return null;
    if ((p1.settings !== undefined || p2.settings !== undefined) &&
        !sameSettings(p1.settings, p2.settings)) return null;
    return (p2.probability - p1.probability) * 100;
  }

  const api = Object.freeze({ evaluate, budget, cagr, jump, compareForecasts });
  if (typeof window !== 'undefined') window.AptoModel = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
