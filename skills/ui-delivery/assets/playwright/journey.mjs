/** One measurement for an existing browser scenario. Product callbacks own
 * the safe action, resets, readiness and source-of-truth observations. */
import { createHash } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';
import { evidenceContext } from './evidence.mjs';
import { readSurface, reviewOutcome, reviewSurface } from './layout.mjs';

const present = value => typeof value === 'string' && value.trim().length > 0;
const identity = ({ mode, ...context }) => {
  const subject = { ...evidenceContext(context), mode };
  for (const [key, value] of Object.entries(subject)) {
    if (!present(value) || !/^[a-zA-Z0-9._:-]{1,64}$/.test(value)) {
      throw new TypeError(`use a short nonprivate label for ${key}`);
    }
  }
  return subject;
};

// The same question can occur on two targets. Include its measurements, but
// keep the receipt small and independent of wire order and later replies.
const questionKey = ({ reply, ...question }) => JSON.stringify(question, (_, value) =>
  value && typeof value === 'object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(key => [key, value[key]])) : value);
const surfaceKey = keys => createHash('sha256')
  .update(JSON.stringify([...keys].sort())).digest('base64url');

/** Keep the first choice independent of detector questions and later outcomes.
 * Supply labels rather than customer data. A lost interaction must not erase the
 * first reading or turn the remaining questions into a clean measurement. */
export async function reviewTask(page, {
  context, mode, first, exercise, answer = () => undefined,
} = {}) {
  const subject = identity({ ...context, mode });
  const view = await readSurface(page, { context: subject });
  const reading = await first(page);
  const { choice, cue, predicted, concerns = [] } = reading ?? {};
  if (![choice, cue, predicted].every(present) || !Array.isArray(concerns) ||
      ![...concerns].every(item => present(item?.question))) {
    throw new TypeError('a first choice, visible cue, prediction and any open questions are required');
  }
  const questions = concerns.map(({ question }, concernIndex) => ({ question, kind: 'first-reading', concernIndex }));
  const initial = { choice, cue, predicted, concerns: questions.map(q => q.question) };
  let outcome;
  try {
    outcome = await exercise(page, choice);
  } catch {
    // The test runner keeps its own diagnostics. Never forward a raw browser error to a hook.
    outcome = undefined;
  }
  const { observed, comparison } = outcome ?? {};
  const surface = [];
  const report = reviewSurface(view, question => {
    if (question.kind !== 'first-reading' && question.kind !== 'task') {
      // Separate identical measurements in different panes from a retry
      // of one answer. These are local questions built by readSurface.
      question.surfaceIndex = surface.length;
      surface.push(questionKey(question));
    }
    if (question.kind === 'task') return { decision: 'explained', cue, predicted, observed, comparison };
    return answer(question, outcome);
  }, questions);
  if (!present(observed) || !present(comparison)) {
    report.inconclusive.push({ kind: 'journey', question: 'Which step or comparison was not reached?' });
    report.pass = false;
  }
  if (surface.length) initial.surface = surfaceKey(surface);
  return { ...report, mode, initial };
}

const validReading = reading => [reading?.choice, reading?.cue, reading?.predicted].every(present) &&
  Array.isArray(reading.concerns) && [...reading.concerns].every(present);

function readingGaps(initial, report) {
  const gaps = new Set();
  const seen = new Map();
  const groups = ['explained', 'inconclusive', 'findings'];
  for (const group of groups) {
    if (!Array.isArray(report[group])) return ['report'];
    for (const row of report[group]) if (!present(row?.kind) || !present(row.question)) return ['report'];
  }
  if (!validReading(initial) || !validReading(report.initial)) return ['reading'];
  // An older caller may supply only the reader's original fields. Still
  // check the surface in the report, and never drop a supplied receipt.
  const original = !Object.hasOwn(initial, 'surface') && Object.hasOwn(report.initial, 'surface')
    ? { ...initial, surface: report.initial.surface } : initial;
  if (!isDeepStrictEqual(original, report.initial)) gaps.add('initial');
  const surface = Object.hasOwn(original, 'surface') ? new Map() : null;
  const indexed = groups.some(group => report[group].some(row => row.kind === 'first-reading' &&
    Object.hasOwn(row, 'concernIndex')));
  const legacy = new Map();
  if (!indexed) initial.concerns.forEach((text, index) => legacy.set(text, legacy.has(text) ? null : index));
  let task;
  for (const group of groups) {
    for (const row of report[group]) {
      if (reviewOutcome(row.reply) !== group) {
        gaps.add(row.kind === 'first-reading' && Number.isSafeInteger(row.concernIndex)
          ? `evidence:${row.concernIndex}` : 'evidence');
      }
      if (row.kind === 'task') {
        if (row.reply?.cue !== initial.cue || row.reply?.predicted !== initial.predicted ||
            (task && !isDeepStrictEqual(task, row))) gaps.add('task');
        task = row;
      }
      if (row.kind !== 'first-reading') {
        if (surface && row.kind !== 'journey' && row.kind !== 'task') {
          const key = questionKey(row);
          if (surface.has(key) && !isDeepStrictEqual(surface.get(key), row.reply)) gaps.add('surface');
          surface.set(key, row.reply);
        }
        continue;
      }
      const index = indexed ? row.concernIndex : legacy.get(row.question);
      if (!Number.isSafeInteger(index)) {
        gaps.add('address');
        continue;
      }
      if (index < 0 || index >= initial.concerns.length) gaps.add(`unknown:${index}`);
      else if (row.question !== initial.concerns[index]) gaps.add(`changed:${index}`);
      if (seen.has(index) && !isDeepStrictEqual(seen.get(index), row)) gaps.add(`conflict:${index}`);
      else seen.set(index, row);
    }
  }
  if (surface && original.surface !== surfaceKey(surface.keys())) gaps.add('surface');
  for (const index of initial.concerns.keys()) if (!seen.has(index)) gaps.add(`missing:${index}`);
  return [...gaps];
}

/** Match before reading a verdict. Name the missing dimensions without leaking their values. */
export function matchReview(expected, report) {
  const subject = identity(expected);
  if (!report) return { status: 'unresolved', gaps: ['report'] };
  const gaps = Object.keys(subject).filter(key =>
    subject[key] !== (key === 'mode' ? report.mode : report.context?.[key]));
  if (gaps.length) return { status: 'unresolved', gaps };
  const initial = Object.hasOwn(expected, 'initial') ? expected.initial : report.initial;
  const differences = readingGaps(initial, report);
  if (differences.includes('report')) return { status: 'unresolved', gaps: differences };
  if (report.findings.length) return { status: 'defect', gaps: [...differences, ...report.inconclusive.map(q => q.kind)] };
  if (differences.length) return { status: 'unresolved', gaps: differences };
  if (report.pass !== true || report.inconclusive.length ||
      !report.explained.some(q => q.kind === 'task')) gaps.push('reading');
  return { status: gaps.length ? 'unresolved' : 'checked', gaps };
}

/** A log line omits the reading and is never a certificate of coverage. */
export function reviewLine(expected, report) {
  const subject = identity(expected);
  const { status } = matchReview(expected, report);
  return 'ASSAY_UI_REVIEW ' + JSON.stringify({ ...subject, status });
}

const scalar = value => present(value) || typeof value === 'boolean' || Number.isFinite(value);

/** Replay one task on disposable data. setup returns an observed starting-state
 * key, condition reads the one property changed by vary. Keep all raw values
 * local to the comparison. A field name in the result must be a public label. */
export async function comparePaths(page, {
  context, setup, condition, vary, act, observe, expected, changed = expected,
} = {}) {
  const subject = evidenceContext(context);
  const fields = Object.keys(expected ?? {});
  if (!fields.length || fields.length !== Object.keys(changed ?? {}).length ||
      !fields.every(key => present(key) && Object.hasOwn(changed, key) &&
        scalar(expected[key]) && scalar(changed[key]))) {
    throw new TypeError('both paths need expectations for the same nonempty set of fields');
  }
  for (const [name, callback] of Object.entries({ setup, condition, vary, act, observe })) {
    if (typeof callback !== 'function') throw new TypeError(`${name} must be a function`);
  }
  const findings = [], inconclusive = [], visited = [];
  let start, original;
  for (const [path, wanted] of [['baseline', expected], ['variant', changed]]) {
    let step = 'setup';
    const missing = () => inconclusive.push({ kind: 'path', path, step });
    try {
      const key = await setup(page);
      const before = await condition(page);
      if (!scalar(key) || !scalar(before)) {
        missing();
        break;
      }
      if (path === 'baseline') {
        start = key;
        original = before;
      } else {
        if (key !== start || before !== original) {
          missing();
          break;
        }
        step = 'intervention';
        await vary(page);
        const after = await condition(page);
        if (!scalar(after) || after === original) {
          missing();
          break;
        }
      }
      step = 'action';
      await act(page);
      step = 'observation';
      const result = await observe(page);
      for (const field of fields) {
        const entry = { kind: 'path', path, field };
        if (!Object.hasOwn(result ?? {}, field) || !scalar(result[field])) inconclusive.push(entry);
        else if (result[field] !== wanted[field]) findings.push(entry);
      }
      visited.push(path);
    } catch {
      missing();
      break;
    }
  }
  return { context: subject, visited, findings, inconclusive,
    pass: visited.length === 2 && !findings.length && !inconclusive.length };
}
