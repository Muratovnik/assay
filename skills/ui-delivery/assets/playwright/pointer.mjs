import { evidenceContext } from './evidence.mjs';

const MAX_SAMPLES = 401;
const FRAME_TIMEOUT_MS = 1000;

async function surfaceIssue(page, point, selector, capture) {
  let deadline;
  try {
    return await Promise.race([
      page.evaluate(async ({ x, y, selector, capture }) => {
        await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return 'outside-viewport';
        const receiver = document.elementFromPoint(x, y);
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
    if (selector) document.documentElement.matches(selector);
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
