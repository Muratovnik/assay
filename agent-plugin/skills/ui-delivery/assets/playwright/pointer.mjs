import { evidenceContext } from './evidence.mjs';

const MAX_SAMPLES = 401;
const FRAME_TIMEOUT_MS = 1000;

/** Suggest viewport coordinates only. Nothing here moves the pointer or decides
 * what should appear. Recheck the state and the receiving surface before use. */
export async function inspectBoundaries(page, scope) {
  return page.evaluate((selector) => {
    const doc = Document.prototype;
    const roots = doc.querySelectorAll.call(document, selector);
    if (roots.length !== 1) throw new Error(`Expected one target: ${selector}; got ${roots.length}`);
    const root = roots[0];
    const paths = [], groups = new Map();
    let flatControls = 0, omitted = 0;
    const inView = (r) => r.right > 0 && r.left < innerWidth && r.bottom > 0 && r.top < innerHeight;
    const shown = (el) => el.checkVisibility({ opacityProperty: true, visibilityProperty: true });
    const control = 'button,[role=button],[role=img][tabindex],[tabindex][aria-label]';
    const figure = 'figure,[role=figure],[role=graphics-document]';
    const unit = parseFloat(getComputedStyle(Reflect.get(doc, 'documentElement', document)).fontSize);
    for (const mark of root.querySelectorAll(control)) {
      const chart = mark.closest(figure);
      if (!chart || !root.contains(chart) || !shown(mark)) continue;
      const r = mark.getBoundingClientRect();
      if (!inView(r) || !(r.width || r.height)) continue;
      if (!r.width || !r.height) { flatControls++; continue; }
      const parent = mark.parentElement;
      if (!groups.has(parent)) groups.set(parent, { chart, marks: [] });
      groups.get(parent).marks.push({ mark, r });
    }

    const middle = (a, b) => Math.max(Math.ceil(a), Math.floor((a + b) / 2));
    const hit = (p) => doc.elementFromPoint.call(document, p.x, p.y);
    const add = (kind, from, to) => {
      if (paths.length < 12) paths.push({ kind, from, to });
      else omitted++;
    };
    for (const [parent, { chart, marks }] of groups) {
      const frame = parent.getBoundingClientRect();
      for (const [near, far, cross, end, point] of [
        ['top', 'bottom', 'left', 'right', (y, x) => ({ x, y })],
        ['left', 'right', 'top', 'bottom', (x, y) => ({ x, y })],
      ]) {
        // Prefer the narrowest reachable gap in each direction. The first
        // boundary can skip a small but independently actionable segment.
        let best;
        marks.sort((a, b) => a.r[near] - b.r[near]);
        for (const [i, a] of marks.entries()) {
          // Consecutive entries in a sorted grid can be diagonal neighbors.
          for (let j = i + 1; j < marks.length; j++) {
            const b = marks[j], gap = b.r[near] - a.r[far];
            if (gap > Math.min(12, unit) || (best && gap >= best.gap)) break;
            const start = Math.max(a.r[cross], b.r[cross]), stop = Math.min(a.r[end], b.r[end]);
            if (gap < 0 || stop - start < 1) continue;
            const line = middle(start, stop);
            const first = Math.max(Math.ceil(a.r[near]), Math.floor(a.r[far] - 1));
            const last = Math.min(Math.ceil(b.r[far]) - 1, Math.ceil(b.r[near] + 1));
            if (!gap || first >= a.r[far] || last < b.r[near]) break;
            const from = point(first, line), to = point(last, line);
            if (a.mark.contains(hit(from)) && b.mark.contains(hit(to))) best = { gap, from, to };
            break;
          }
        }
        if (best) add('gap', best.from, best.to);
        // A painted dot can be distinct from its interactive sibling. Probe
        // across the frame edge while staying inside the same small mark.
        for (const child of parent.children) {
          if (child.childElementCount || !shown(child)) continue;
          const r = child.getBoundingClientRect();
          if (Math.min(r.width, r.height) < 3 || Math.max(r.width, r.height) > Math.min(32, 2 * unit)) continue;
          const edge = [frame[far], frame[near]].find((at) => r[near] < at && at < r[far]);
          const start = Math.max(r[cross], frame[cross]), stop = Math.min(r[end], frame[end]);
          if (edge === undefined || stop - start < 1) continue;
          const line = middle(start, stop);
          const first = middle(r[near], edge), last = middle(edge, r[far]);
          if (first >= edge || last >= r[far]) continue;
          const from = point(first, line), to = point(last, line);
          if (!chart.contains(hit(from)) || !chart.contains(hit(to))) continue;
          add('edge', from, to);
          break;
        }
      }
    }
    return { paths, flatControls, omitted };
  }, scope);
}

async function surfaceIssue(page, point, selector, capture) {
  let deadline;
  try {
    return await Promise.race([
      page.evaluate(async ({ x, y, selector, capture }) => {
        await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return 'outside-viewport';
        const receiver = Document.prototype.elementFromPoint.call(document, x, y);
        const surface = selector ? receiver?.closest(selector) : receiver;
        if (!surface) return 'missing-surface';
        if (capture.matches !== 1) return 'unconfirmed-pointermove';
        if (capture.receiver !== surface) return 'different-receiver';
        return null;
      }, { ...point, selector, capture }),
      new Promise((resolve) => { deadline = setTimeout(resolve, FRAME_TIMEOUT_MS, 'frame-unavailable'); }),
    ]);
  } finally {
    clearTimeout(deadline);
  }
}

async function moveAndCheck(page, point, surface, ready) {
  const capture = await page.evaluateHandle(({ x, y, selector }) => {
    if (selector) Reflect.get(Document.prototype, 'documentElement', document).matches(selector);
    const controller = new AbortController();
    const state = { matches: 0, receiver: null, stop: () => controller.abort() };
    // Chromium can report fractional coordinates at single precision.
    const at = (actual, requested) => actual === requested || actual === Math.fround(requested);
    window.addEventListener('pointermove', (event) => {
      if (!event.isTrusted || event.pointerType !== 'mouse' || !event.isPrimary ||
          !at(event.clientX, x) || !at(event.clientY, y)) return;
      state.matches++;
      const target = event.target;
      state.receiver = state.matches === 1 && target instanceof Element
        ? (selector ? target.closest(selector) : target)
        : null;
    }, { capture: true, passive: true, signal: controller.signal });
    return state;
  }, { ...point, selector: surface });
  try {
    try {
      await page.mouse.move(point.x, point.y);
    } finally {
      await capture.evaluate((state) => state.stop());
    }
    const unmeasured = await surfaceIssue(page, point, surface, capture);
    if (unmeasured || !ready) return unmeasured;
    if (await ready(page, point) === false) return 'not-ready';
    return await surfaceIssue(page, point, surface, capture);
  } finally {
    await capture.dispose();
  }
}

async function observePoint(page, point, { surface, ready, read }) {
  const unmeasured = await moveAndCheck(page, point, surface, ready);
  if (unmeasured) return { unmeasured };
  const value = await read(page, point);
  if (value === null || (typeof value === 'string' && value.trim())) return { value };
  return { unmeasured: 'unreadable' };
}

/** Samples a short main-frame pointer path in CSS pixels, returning runs of equal observations.
 * The first move positions the mouse. The return retraces the sampled coordinates.
 * An explicit null from read records an absent response on a verified receiving surface.
 * Run on a dedicated page without concurrent input. A move without a matching event is unmeasured.
 * Callers own the timeout and failure of their optional readiness and read callbacks.
 */
export async function walkPointer(page, { context, from, to, surface, ready, read } = {}) {
  const provenance = evidenceContext(context);
  if (![from?.x, from?.y, to?.x, to?.y].every(Number.isFinite)) {
    throw new TypeError('from and to require finite CSS pixel coordinates');
  }
  if (typeof read !== 'function' || (ready !== undefined && typeof ready !== 'function')) {
    throw new TypeError('read and optional ready must be functions');
  }
  if (surface !== undefined && (typeof surface !== 'string' || !surface.trim())) {
    throw new TypeError('surface must be a non-empty CSS selector');
  }
  const start = { x: from.x, y: from.y };
  const end = { x: to.x, y: to.y };
  const dx = end.x - start.x;
  const dy = end.y - start.y;
  const steps = Math.ceil(Math.hypot(dx, dy));
  const samples = 2 * steps + 1;
  if (samples > MAX_SAMPLES) throw new RangeError(`pointer walk is limited to ${MAX_SAMPLES} samples`);

  const runs = [];
  for (let index = 0; index < samples; index++) {
    const step = Math.min(index, samples - 1 - index);
    const fraction = steps ? step / steps : 0;
    const point = step === steps ? end : { x: start.x + fraction * dx, y: start.y + fraction * dy };
    const direction = index <= steps ? 'out' : 'back';
    const observation = await observePoint(page, point, { surface, ready, read });
    const previous = runs.at(-1);
    if (previous && previous.value === observation.value && previous.unmeasured === observation.unmeasured) {
      previous.to = point;
      previous.samples++;
      if (previous.direction !== direction) previous.direction = 'both';
    } else {
      runs.push({ direction, from: point, to: point, samples: 1, ...observation });
    }
  }
  return { context: provenance, from: start, to: end, samples, runs };
}
