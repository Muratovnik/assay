/** Optional examples for an existing Playwright harness; no runner or policy installation. */
const nonEmpty = (value, name) => {
  if (typeof value !== 'string' || !value.trim()) throw new TypeError(`${name} is required`);
  return value;
};

export function evidenceContext(context) {
  const result = {};
  for (const key of ['build', 'scenario', 'state', 'data']) {
    result[key] = nonEmpty(context?.[key], key);
  }
  return result;
}

/** One synchronous DOM observation. Does not scroll, focus, click or wait for settlement.
 * Top-document CSS selectors only. These are observations, NOT an actionability oracle.
 * No field values, text contents, HTML, URL query strings or cookies are collected.
 */
export async function observeUi(page, { context, targets, regions = {} }) {
  const provenance = evidenceContext(context);
  for (const [group, entries] of Object.entries({ targets, regions })) {
    if (!entries || typeof entries !== 'object' || Array.isArray(entries)) {
      throw new TypeError(`${group} must be a selector map`);
    }
    for (const [name, selector] of Object.entries(entries)) {
      nonEmpty(name, 'target name');
      nonEmpty(selector, 'selector');
    }
  }
  if (!Object.keys(targets).length) throw new TypeError('at least one target is required');
  const observed = await page.evaluate(({ targets, regions }) => {
    const one = (selector) => {
      const matches = document.querySelectorAll(selector);
      if (matches.length !== 1) throw new Error(`Expected one target: ${selector}; got ${matches.length}`);
      return matches[0];
    };
    const viewport = { width: innerWidth, height: innerHeight };
    const rectangle = (r) => ({ x: r.x, y: r.y, width: r.width, height: r.height });
    const targetData = Object.fromEntries(Object.entries(targets).map(([name, selector]) => {
      const element = one(selector);
      const r = element.getBoundingClientRect();
      const style = getComputedStyle(element);
      const width = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0));
      const height = Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
      const positions = [[0.5, 0.5], [0.1, 0.1], [0.9, 0.1], [0.1, 0.9], [0.9, 0.9]];
      const hits = positions.map(([fx, fy]) => {
        const x = r.left + r.width * fx;
        const y = r.top + r.height * fy;
        const receiver = r.width > 0 && r.height > 0 ? document.elementFromPoint(x, y) : null;
        return { x, y, receivesPointer: !!receiver && (receiver === element || element.contains(receiver)) };
      });
      return [name, {
        selector, rect: rectangle(r),
        viewportIntersection: r.width * r.height > 0 ? width * height / (r.width * r.height) : 0,
        focused: document.activeElement === element,
        disabled: element.matches(':disabled'), ariaDisabled: element.getAttribute('aria-disabled'),
        display: style.display, visibility: style.visibility, opacity: style.opacity,
        hits,
      }];
    }));
    const regionData = Object.fromEntries(Object.entries(regions).map(([name, selector]) => {
      const element = one(selector);
      return [name, { selector, scrollLeft: element.scrollLeft, scrollTop: element.scrollTop,
        clientWidth: element.clientWidth, clientHeight: element.clientHeight,
        scrollWidth: element.scrollWidth, scrollHeight: element.scrollHeight }];
    }));
    return { viewport, scroll: { x: scrollX, y: scrollY }, targets: targetData, regions: regionData,
      reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches,
      forcedColors: matchMedia('(forced-colors: active)').matches,
      observedAt: new Date().toISOString() };
  }, { targets, regions });
  return { context: provenance, ...observed };
}

/** Bounded observations across a transition; the caller performs the real trigger.
 * Sampling may miss frames. This is not a video, smoothness score or endpoint approval.
 */
export async function observeUiSequence(page, options, samples) {
  if (!Number.isSafeInteger(samples) || samples < 1 || samples > 600) {
    throw new TypeError('samples must be between 1 and 600 (capture resource bound)');
  }
  const result = [];
  for (let index = 0; index < samples; index++) {
    result.push(await observeUi(page, options));
    if (index + 1 < samples) {
      await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => resolve())));
    }
  }
  return result;
}

/** Use a fresh owner-configured @axe-core/playwright builder. Open the state FIRST.
 * Rule selection is explicit. Scan/attachment errors propagate; no fallback to a pass.
 * The returned summary intentionally excludes raw HTML. Preserve incompletes separately.
 */
export async function scanAccessibility(page, { context, scope, rules, createBuilder }) {
  const provenance = evidenceContext(context);
  nonEmpty(scope, 'scope');
  if (!Array.isArray(rules) || !rules.length || rules.some((id) => typeof id !== 'string' || !id.trim())) {
    throw new TypeError('explicit rule IDs are required');
  }
  if (typeof createBuilder !== 'function') throw new TypeError('createBuilder is required');
  const target = page.locator(scope);
  if (await target.count() !== 1 || !await target.isVisible()) {
    throw new Error('Accessibility scope must identify one visible container in the intended state');
  }
  const raw = await createBuilder({ page }).include(scope).withRules([...new Set(rules)]).analyze();
  const flatten = (items, kind) => items.flatMap((item) => item.nodes.map((node) => ({
    kind, rule: item.id, target: node.target, impact: item.impact ?? null, helpUrl: item.helpUrl,
  })));
  return { context: provenance, scope, rules: [...new Set(rules)],
    engine: raw.testEngine, observedAt: raw.timestamp,
    findings: [...flatten(raw.violations, 'violation'), ...flatten(raw.incomplete, 'needs-review')] };
}

/** Exact, state-local waivers, never file globs or taste rules. No composite quality score.
 * Unmatched/expired waivers remain visible so stale exceptions cannot silently accumulate.
 */
export function triageFindings(report, waivers = [], today = new Date().toISOString().slice(0, 10)) {
  evidenceContext(report.context);
  const validDate = (value) => typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value)
    && !Number.isNaN(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value;
  if (!validDate(today)) throw new TypeError('today must be an ISO calendar date');
  const exactTarget = (target) => Array.isArray(target) && target.length > 0
    && target.every((part) => typeof part === 'string' && part.trim() && !part.includes('*'));
  for (const waiver of waivers) {
    for (const key of ['rule', 'scenario', 'state', 'reason']) nonEmpty(waiver[key], `waiver.${key}`);
    if (!exactTarget(waiver.target) || !validDate(waiver.expires) || waiver.rule.includes('*')) {
      throw new TypeError('waivers require an exact target/rule and valid expiry date');
    }
  }
  const unique = new Map();
  for (const item of report.findings) {
    if (!['violation', 'needs-review'].includes(item.kind) || !Array.isArray(item.target)) {
      throw new TypeError('unsupported finding');
    }
    nonEmpty(item.rule, 'finding.rule');
    const key = JSON.stringify([item.kind, item.rule, item.target]);
    if (!unique.has(key)) unique.set(key, item);
  }
  const used = new Set();
  const active = [], waived = [], needsReview = [];
  for (const item of unique.values()) {
    // An inconclusive result cannot become a successful check by adding a waiver.
    if (item.kind === 'needs-review') { needsReview.push(item); continue; }
    const index = waivers.findIndex((w) => w.rule === item.rule
      && JSON.stringify(w.target) === JSON.stringify(item.target)
      && w.scenario === report.context.scenario && w.state === report.context.state && w.expires >= today);
    if (index < 0) active.push(item);
    else { used.add(index); waived.push({ finding: item, waiver: waivers[index] }); }
  }
  return { context: report.context, active, needsReview, waived,
    unusedWaivers: waivers.filter((_, index) => !used.has(index)) };
}

/** Exercise one product-owned way out of a disposable editor. The callbacks identify the
 * same record and wait for real readiness. Retain the relations, never the entered values.
 */
export async function checkEditReturn(page, {
  context, editor, readSource, open, readDraft, change, leave, expect,
} = {}) {
  const identity = evidenceContext(context);
  const outcomes = { discard: ['original', 'original'], resume: ['original', 'edited'], commit: ['edited', 'edited'] };
  if (typeof expect !== 'string' || !Object.hasOwn(outcomes, expect)) {
    throw new TypeError('expect must be discard, resume or commit');
  }
  if (typeof editor?.isVisible !== 'function') throw new TypeError('editor must be a locator');
  for (const [name, callback] of Object.entries({ readSource, open, readDraft, change, leave })) {
    if (typeof callback !== 'function') throw new TypeError(`${name} must be a function`);
  }
  const observable = value => typeof value === 'string' || typeof value === 'boolean' || Number.isFinite(value);
  const evidence = {};
  const report = (status, reason) => {
    const entry = { kind: 'edit-return', expect, reason };
    return {
      context: identity, status, evidence,
      findings: status === 'refuted' ? [entry] : [],
      inconclusive: status === 'unverified' ? [entry] : [],
    };
  };
  if (await editor.isVisible()) return report('unverified', 'editor already open');
  const original = await readSource(page);
  if (!observable(original)) return report('unverified', 'missing original value');
  await open(page, 'initial');
  if (!await editor.isVisible()) return report('unverified', 'editor did not open');
  if (await readDraft(page) !== original) return report('unverified', 'starting values differ');
  await change(page);
  if (!await editor.isVisible()) return report('unverified', 'edit closed the editor');
  const edited = await readDraft(page);
  const comparable = value => observable(value) && typeof value === typeof original;
  if (!comparable(edited) || edited === original) return report('unverified', 'no distinct edit observed');

  await leave(page);
  if (await editor.isVisible()) return report('unverified', 'editor did not close');
  const relation = value => value === original ? 'original' : value === edited ? 'edited' : 'other';
  const source = await readSource(page);
  if (!comparable(source)) return report('unverified', 'missing result outside editor');
  evidence.source = relation(source);
  await open(page, 'return');
  if (!await editor.isVisible()) return report('unverified', 'editor did not reopen');
  const reopened = await readDraft(page);
  if (!comparable(reopened)) return report('unverified', 'missing value on return');
  evidence.reopened = relation(reopened);
  const [outside, inside] = outcomes[expect];
  return evidence.source === outside && evidence.reopened === inside
    ? report('verified') : report('refuted', 'unexpected value outside or on return');
}

/** Check for newly rendered DOM text across a real interaction. An absence requires an active
 * trial through its product-owned readiness marker and a separate run that shows the effect.
 * The application supplies the selectors, action, and a fresh setup for the control. The supplied
 * timeout bounds an attempt and yields unverified if the evidence never arrives.
 */
export async function checkVisibleEffect(page, {
  context, selector, text, expect, trial, control, timeoutMs = 1500,
} = {}) {
  const provenance = evidenceContext(context);
  nonEmpty(selector, 'effect selector');
  nonEmpty(text, 'effect text');
  if (expect !== 'present' && expect !== 'absent') throw new TypeError('expect must be present or absent');
  if (!Number.isSafeInteger(timeoutMs) || timeoutMs < 1) throw new TypeError('timeoutMs must be a positive integer');
  validateEffectTrial(trial);
  if (control !== undefined) {
    validateEffectTrial(control);
    if (control.text !== undefined) nonEmpty(control.text, 'control text');
    if (typeof control.reset !== 'function') throw new TypeError('control reset must prepare a fresh trial');
  }

  const evidence = { trial: await runEffectTrial(page, { selector, text, timeoutMs }, trial) };
  const entry = { class: 'visible-effect', target: selector };
  const report = (status, reason) => ({
    context: provenance, status, evidence,
    findings: status === 'refuted' ? [{ ...entry, kind: expect === 'present' ? 'missing-text' : 'unexpected-text', reason }] : [],
    inconclusive: status === 'unverified' ? [{ ...entry, expect, reason }] : [],
  });
  const result = evidence.trial;
  if (result.outcome === 'seen') {
    return expect === 'present' ? report('observed') : report('refuted', 'unexpected rendered text appeared');
  }
  if (result.outcome !== 'ready') return report('unverified', result.reason);
  if (!control) return report('unverified', 'a conclusion of absence requires a positive control');

  try {
    await control.reset(page);
  } catch {
    return report('unverified', 'could not prepare the positive control');
  }
  evidence.control = await runEffectTrial(page, { selector, text: control.text ?? text, timeoutMs }, control);
  if (evidence.control.outcome !== 'seen') {
    return report('unverified', 'positive control did not show its expected rendered text');
  }
  return expect === 'present'
    ? report('refuted', 'expected rendered text did not appear before confirmed readiness') : report('observed');
}

function validateEffectTrial(trial) {
  nonEmpty(trial?.active, 'active-state selector');
  if (trial.ready !== undefined) nonEmpty(trial.ready, 'readiness selector');
  if (typeof trial.trigger !== 'function') throw new TypeError('trial trigger must perform the interaction');
}

async function runEffectTrial(page, options, { active, ready, trigger }) {
  let observer, timer, timedOut = false;
  const incomplete = (reason) => ({ outcome: 'incomplete', reason });
  const dispose = async () => {
    const handle = observer;
    observer = undefined;
    if (!handle) return;
    // Navigation may have destroyed the observed document and its scheduled frames.
    await handle.evaluate(({ cancel }) => cancel()).catch(() => {});
    await handle.dispose().catch(() => {});
  };
  const expired = new Promise((resolve) => {
    timer = setTimeout(() => {
      timedOut = true;
      resolve(incomplete('interaction or browser observation timed out'));
    }, options.timeoutMs);
  });
  const observe = async () => {
    const handle = await page.evaluateHandle(watchVisibleEffect, { ...options, active, ready });
    observer = handle;
    if (timedOut) return dispose();
    const baseline = await handle.evaluate(({ before }) => before);
    if (timedOut) return;
    if (baseline) return incomplete(baseline);

    const action = Promise.resolve().then(() => trigger(page));
    const reading = handle.evaluate(({ result }) => result);
    const [, result] = await Promise.all([action, reading]);
    return result;
  };
  try {
    return await Promise.race([observe(), expired]);
  } catch {
    return incomplete('could not perform the interaction or observe the current document');
  } finally {
    clearTimeout(timer);
    const disposal = dispose();
    // A suspended document can also stall cleanup. The browser-side timer backs up cancellation.
    if (!timedOut) await disposal;
  }
}

function watchVisibleEffect({ selector, text, active, ready, timeoutMs }) {
  const normalize = (value) => value.replace(/\s+/gu, ' ').trim();
  const expected = normalize(text);
  const started = performance.now();

  // Match a phrase in DOM text, then inspect exactly its characters rather than the container box.
  // Native box visibility covers hidden display, opacity and content-visibility. A phrase must fit
  // inside the viewport and ordinary overflow boxes. Unknown clips and masks leave it unverified.
  const textBox = (node, start, end) => {
    const parent = node.parentElement;
    const style = getComputedStyle(parent);
    if (style.visibility !== 'visible' || style.webkitTextFillColor === 'rgba(0, 0, 0, 0)') return false;
    let box = parent;
    while (box && getComputedStyle(box).display === 'contents') box = box.parentElement;
    if (!box?.checkVisibility({ opacityProperty: true, contentVisibilityAuto: true })) return false;

    const range = document.createRange();
    range.setStart(node, start);
    range.setEnd(node, end);
    const rects = Array.from(range.getClientRects()).filter((rect) => rect.width > 0 && rect.height > 0);
    if (!rects.length) return false;

    let left = 0, top = 0, right = innerWidth, bottom = innerHeight;
    let uncertain = false;
    for (let ancestor = box; ancestor; ancestor = ancestor.parentElement) {
      const css = getComputedStyle(ancestor);
      if (css.clipPath === 'inset(50%)' || /^rect\(0px, 0px, 0px, 0px\)$/.test(css.clip)) return false;
      if (css.clipPath !== 'none' || css.clip !== 'auto' || css.maskImage !== 'none' || css.filter !== 'none') {
        uncertain = true;
      }
      if (css.display === 'inline' || css.display === 'contents'
        || (css.overflowX === 'visible' && css.overflowY === 'visible')) continue;
      const rect = ancestor.getBoundingClientRect();
      if (css.overflowX !== 'visible') {
        const edge = rect.left + ancestor.clientLeft;
        left = Math.max(left, edge);
        right = Math.min(right, edge + ancestor.clientWidth);
      }
      if (css.overflowY !== 'visible') {
        const edge = rect.top + ancestor.clientTop;
        top = Math.max(top, edge);
        bottom = Math.min(bottom, edge + ancestor.clientHeight);
      }
    }
    const contained = rects.every((rect) => rect.left >= left - 0.5 && rect.top >= top - 0.5
      && rect.right <= right + 0.5 && rect.bottom <= bottom + 0.5);
    return contained && (uncertain ? null : true);
  };
  const renderedText = () => {
    let uncertain = false;
    for (const element of document.querySelectorAll(selector)) {
      const rendered = normalize(element.innerText ?? '');
      if (!rendered.includes(expected)) continue;

      const nodes = [];
      let source = '';
      // innerText accounts for the browser's composition. Reconstruct offsets only where
      // DOM ranges can be aligned with it. An element can render text without a box of its own.
      const collect = (element, style) => {
        for (const child of element.childNodes) {
          if (child.nodeType === Node.TEXT_NODE && style.visibility === 'visible') {
            nodes.push({ node: child, start: source.length });
            source += child.data;
          }
          if (child.nodeType !== Node.ELEMENT_NODE || child.matches('script, style, template, noscript')) continue;
          const css = getComputedStyle(child);
          if (css.display === 'none' || css.contentVisibility === 'hidden') continue;
          if (child.tagName === 'BR' && css.visibility === 'visible') source += ' ';
          const block = ['block', 'flow-root', 'list-item', 'table', 'table-row', 'table-cell', 'flex', 'grid'].includes(css.display);
          if (block) source += ' ';
          collect(child, css);
          if (block) source += ' ';
        }
      };
      const style = getComputedStyle(element);
      if (style.display === 'none' || style.contentVisibility === 'hidden') continue;
      collect(element, style);
      if (normalize(source) !== rendered) {
        uncertain = true;
        continue;
      }
      // Preserve source offsets across runs of collapsible whitespace and nested inline text.
      const phrase = [...source.matchAll(/\s+|[^\s]/gu)];
      const normalized = phrase.map(({ 0: part }) => /\s/u.test(part) ? ' ' : part);
      // Offsets below index UTF-16 code units, as both String and Range do.
      const mapped = normalized.flatMap((part, index) => Array(part.length).fill(phrase[index]));
      const content = normalized.join('');
      for (let index = content.indexOf(expected); index >= 0; index = content.indexOf(expected, index + 1)) {
        const first = mapped[index], last = mapped[index + expected.length - 1];
        const from = first.index, to = last.index + last[0].length;
        const boxes = nodes.filter(({ node, start }) => start < to && start + node.length > from)
          .map(({ node, start }) => {
            const low = Math.max(0, from - start), high = Math.min(node.length, to - start);
            return !node.data.slice(low, high).trim() || textBox(node, low, high);
          });
        if (boxes.every((box) => box === true)) return true;
        if (boxes.every((box) => box !== false)) uncertain = true;
      }
    }
    return uncertain ? null : false;
  };

  let before;
  if (document.querySelector(active)) before = 'interaction was active before the trigger';
  else if (ready && document.querySelector(ready)) before = 'readiness already matched before the trigger';
  else if (renderedText() !== false) before = 'expected text was visible or ambiguous before the trigger';
  if (before) return { before, cancel() {} };

  let finish, timer, frame, activated, readinessFrames = 0, samples = 0, ambiguous = false;
  const result = new Promise((resolve) => { finish = resolve; });
  const complete = (outcome, reason) => {
    cancelAnimationFrame(frame);
    clearTimeout(timer);
    finish({ outcome, samples, elapsedMs: Math.round(performance.now() - started), ...(reason ? { reason } : {}) });
  };
  const sample = () => {
    try {
      samples++;
      const current = document.querySelector(active);
      if (activated && current !== activated) return complete('incomplete', 'interaction ended before evidence arrived');
      if (current) {
        activated = current;
        const visible = renderedText();
        if (visible === true) return complete('seen');
        ambiguous ||= visible === null;
        readinessFrames = ready && document.querySelector(ready) ? readinessFrames + 1 : 0;
        if (readinessFrames === 2) {
          return ambiguous ? complete('incomplete', 'could not confirm the rendered characters and geometry') : complete('ready');
        }
      }
      frame = requestAnimationFrame(sample);
    } catch {
      complete('incomplete', 'could not read rendered text in the current document');
    }
  };
  timer = setTimeout(() => complete('incomplete', activated
    ? 'no rendered text or confirmed readiness before deadline' : 'active interaction was not observed'), timeoutMs);
  frame = requestAnimationFrame(sample);
  return { before, result, cancel: () => complete('incomplete', 'observation cancelled') };
}
