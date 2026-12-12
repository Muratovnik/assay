/** Opt-in comparison for readSurface on a disposable page. Leave other scrollers alone.
 * The clip covers the scrollbar strip. It cannot identify which layer supplied a pixel. */
import { settle } from './matrix.mjs';

function strip(element, { axis, path }) {
  if (!element.isConnected || document.querySelector(path) !== element) return null;
  if (element.style.getPropertyPriority('mask-image') === 'important') return null;
  const horizontal = axis === 'x';
  const style = getComputedStyle(element);
  const box = element.getBoundingClientRect();
  if (Math.abs(box.width - element.offsetWidth) > 1 || Math.abs(box.height - element.offsetHeight) > 1) return null;
  const x = box.left + element.clientLeft;
  const y = box.top + element.clientTop;
  const left = box.left + parseFloat(style.borderLeftWidth);
  const right = box.right - parseFloat(style.borderRightWidth);
  const bottom = box.bottom - parseFloat(style.borderBottomWidth);
  const leftGap = x - left;
  const rightGap = right - x - element.clientWidth;
  if (!horizontal && leftGap > 1 && rightGap > 1) return null;
  const startX = Math.ceil(horizontal ? x : leftGap > 1 ? left : x + element.clientWidth);
  const endX = Math.floor(horizontal ? x + element.clientWidth : leftGap > 1 ? x : right);
  const startY = Math.ceil(horizontal ? y + element.clientHeight : y);
  const endY = Math.floor(horizontal ? bottom : y + element.clientHeight);
  if (startX < 0 || startY < 0 || endX > innerWidth || endY > innerHeight ||
      endX - startX < 2 || endY - startY < 2) return null;
  for (const fraction of [0.05, 0.5, 0.95]) {
    const sampleX = startX + (endX - startX) * (horizontal ? fraction : 0.5);
    const sampleY = startY + (endY - startY) * (horizontal ? 0.5 : fraction);
    if (document.elementFromPoint(sampleX, sampleY) !== element) return null;
  }
  return {
    clip: { x: startX, y: startY, width: endX - startX, height: endY - startY },
    offset: horizontal ? element.scrollLeft : element.scrollTop,
    range: horizontal ? (element.scrollWidth - element.clientWidth) * (style.direction === 'rtl' ? -1 : 1)
      : element.scrollHeight - element.clientHeight,
    masked: style.maskImage !== 'none',
  };
}

export async function compareStrip(page, path, axis) {
  if (!/^:root( > :nth-child\([1-9]\d*\))+$/.test(path) || !['x', 'y'].includes(axis)) {
    throw new TypeError('Expected a structural path and scrollbar axis from readSurface');
  }
  const box = await page.$('css:light=' + path);
  if (!box) return { reason: 'scroll box disappeared' };
  const state = () => box.evaluate(strip, { axis, path });
  const move = async (value) => {
    await box.evaluate((el, { axis, value }) =>
      el.scrollTo({ [axis === 'x' ? 'left' : 'top']: value, behavior: 'instant' }), { axis, value });
    return settle(page);
  };
  const samples = [];
  let initial, moved = false;
  try {
    initial = await state();
    if (!initial?.masked || !initial.range) return { reason: 'no complete masked scrollbar strip in view' };
    // At either end a thumb may be entirely clear of the fading region.
    const offsets = new Set([initial.offset, Math.round(initial.range * 0.1), Math.round(initial.range * 0.9)]);
    if (offsets.size === 1) return { reason: 'insufficient scroll range' };
    for (const offset of offsets) {
      if (offset !== initial.offset) {
        moved = true;
        if (!await move(offset)) return { samples, reason: 'scroll did not settle' };
      }
      const current = await state();
      if (!current?.masked || Math.abs(current.offset - offset) > 0.5) {
        return { samples, reason: 'masked position unavailable' };
      }
      const take = (bare) => page.screenshot({ clip: current.clip, scale: 'css', timeout: 2000,
        ...(bare && { style: path + ' { mask-image: none !important }' }) });
      const a = await take(false), b = await take(true);
      if (!b.equals(await take(true)) || !a.equals(await take(false)) ||
          JSON.stringify(current) !== JSON.stringify(await state())) {
        return { samples, reason: 'unstable strip or geometry' };
      }
      samples.push({ offset: current.offset, strip: current.clip, changed: !a.equals(b) });
      if (!a.equals(b)) return { samples, paint: 'changed' };
    }
    return { samples, paint: 'unchanged at sampled offsets' };
  } finally {
    try {
      if (moved && (!await move(initial.offset) || (await state())?.offset !== initial.offset)) {
        throw new Error('Could not restore the scroll position. Reload the fixture.');
      }
    } finally { await box.dispose(); }
  }
}
