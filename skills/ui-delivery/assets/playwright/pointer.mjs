import { evidenceContext } from './evidence.mjs';

const MAX_SAMPLES = 401;
const FRAME_TIMEOUT_MS = 1000;

async function surfaceIssue(page, point, selector) {
  let deadline;
  try {
    return await Promise.race([
      page.evaluate(async ({ x, y, selector }) => {
        await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return 'outside-viewport';
        const receiver = document.elementFromPoint(x, y);
        if (!receiver || (selector && !receiver.closest(selector))) return 'missing-surface';
        return null;
      }, { ...point, selector }),
      new Promise((resolve) => { deadline = setTimeout(resolve, FRAME_TIMEOUT_MS, 'frame-unavailable'); }),
    ]);
  } finally {
    clearTimeout(deadline);
  }
}

async function observePoint(page, point, { surface, ready, read }) {
  let unmeasured = await surfaceIssue(page, point, surface);
  if (!unmeasured && ready) {
    if (await ready(page, point) === false) unmeasured = 'not-ready';
    else unmeasured = await surfaceIssue(page, point, surface);
  }
  if (unmeasured) return { unmeasured };
  const value = await read(page, point);
  if (value === null || (typeof value === 'string' && value.trim())) return { value };
  return { unmeasured: 'unreadable' };
}

/** Samples a short main-frame pointer path in CSS pixels, returning runs of equal observations.
 * The first move positions the mouse. The return retraces the sampled coordinates.
 * An explicit null from read records an absent response on a verified receiving surface.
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
    await page.mouse.move(point.x, point.y);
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
