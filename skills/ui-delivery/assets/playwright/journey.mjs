/** One measurement for an existing browser scenario. Product callbacks own
 * the safe action, resets, readiness and source-of-truth observations. */
import { evidenceContext } from './evidence.mjs';
import { readSurface, reviewSurface } from './layout.mjs';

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
      !concerns.every(item => present(item?.question))) {
    throw new TypeError('a first choice, visible cue, prediction and any open questions are required');
  }
  const questions = concerns.map(({ question }) => ({ question, kind: 'first-reading' }));
  const initial = { choice, cue, predicted, concerns: questions.map(q => q.question) };
  let outcome;
  try {
    outcome = await exercise(page, choice);
  } catch {
    // The test runner keeps its own diagnostics. Never forward a raw browser error to a hook.
    outcome = undefined;
  }
  const { observed, comparison } = outcome ?? {};
  const report = reviewSurface(view, question => {
    if (question.kind === 'task') return { decision: 'explained', cue, predicted, observed, comparison };
    return answer(question, outcome);
  }, questions);
  if (!present(observed) || !present(comparison)) {
    report.inconclusive.push({ kind: 'journey', question: 'Which step or comparison was not reached?' });
    report.pass = false;
  }
  return { ...report, mode, initial };
}

/** Match before reading a verdict. Name the missing dimensions without leaking their values. */
export function matchReview(expected, report) {
  const subject = identity(expected);
  if (!report) return { status: 'unresolved', gaps: ['report'] };
  const gaps = Object.keys(subject).filter(key =>
    subject[key] !== (key === 'mode' ? report.mode : report.context?.[key]));
  if (gaps.length) return { status: 'unresolved', gaps };
  if (!Array.isArray(report.findings) || !Array.isArray(report.inconclusive)) {
    return { status: 'unresolved', gaps: ['report'] };
  }
  if (report.findings.length) return { status: 'defect', gaps: report.inconclusive.map(q => q.kind) };
  if (report.pass !== true || report.inconclusive.length || !present(report.initial?.choice) ||
      !Array.isArray(report.explained) || !report.explained.some(q => q.kind === 'task')) {
    return { status: 'unresolved', gaps: ['reading'] };
  }
  return { status: 'checked', gaps: [] };
}

/** A log line omits the reading and is never a certificate of coverage. */
export function reviewLine(expected, report) {
  const subject = identity(expected);
  const { status } = matchReview(subject, report);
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
