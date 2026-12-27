/** Optional layout measurements for an existing Playwright harness; no runner or policy installation.
 * Passive DOM reads except for the caller's action and the opt-in scrollbar paint probe. Top-document CSS
 * selectors only. Geometry and computed styles are returned; no text contents, field values or HTML.
 */
import { evidenceContext } from './evidence.mjs';
import { readInlineMarks } from './inline-marks.mjs';
import { inspectBoundaries } from './pointer.mjs';

const INDICATOR_PROPERTIES = [
  'outlineStyle', 'outlineWidth', 'outlineColor', 'outlineOffset', 'boxShadow',
  'borderTopWidth', 'borderRightWidth', 'borderBottomWidth', 'borderLeftWidth',
  'borderTopColor', 'borderRightColor', 'borderBottomColor', 'borderLeftColor', 'backgroundColor',
];

const selector = (value, name) => {
  if (typeof value !== 'string' || !value.trim()) throw new TypeError(`${name} selector is required`);
  return value;
};

const tolerance = (value) => {
  if (!Number.isFinite(value) || value < 0) throw new TypeError('tolerance must be a non-negative number');
  return value;
};

const measuredTargets = (measurement) => {
  evidenceContext(measurement?.context);
  const targets = measurement?.targets;
  if (!targets || typeof targets !== 'object' || Array.isArray(targets)) {
    throw new TypeError('measurement must come from measureText');
  }
  return targets;
};

const measured = (targets, name, role) => {
  if (typeof name !== 'string' || !Object.hasOwn(targets, name)) {
    throw new TypeError(`${role} names no measured target: ${String(name)}`);
  }
  return targets[name];
};

const px = (value) => `${Math.round(value * 10) / 10}px`;

/** Text line boxes, first-line position and clipping of each target, as currently rendered.
 * `clipped` reports only text that is actually cut: `overflow` when a box hiding overflow cuts it,
 * and `ellipsis`, `nowrap` or `lineClamp` when that style is in effect on the cut text. With
 * `declared: true`, `declared` also lists those styles wherever they are in effect, cut or not.
 * Visible text: a non-blank text node whose box is displayed, not visibility-hidden, not under
 * opacity 0 and not cut away by an ancestor with non-visible overflow; screen-reader-only text
 * (a clip box of 2px or less, a zero clip rect, clip-path inset(50%)) does not count.
 * Field values and placeholders are not text nodes and are not measured.
 */
export async function measureText(page, { context, targets, declared = false } = {}) {
  const provenance = evidenceContext(context);
  if (!targets || typeof targets !== 'object' || Array.isArray(targets)) {
    throw new TypeError('targets must be a selector map');
  }
  for (const [name, value] of Object.entries(targets)) {
    if (!name.trim()) throw new TypeError('target name is required');
    selector(value, name);
  }
  if (!Object.keys(targets).length) throw new TypeError('at least one target is required');
  if (typeof declared !== 'boolean') throw new TypeError('declared must be a boolean');
  return readLayout(page, provenance, { targets, declared });
}

/** Before interacting, collect clues to decisions and layout in the current view.
 * The questions guide comparison against the task and its outcome, never a verdict. */
export async function readSurface(page, { context, scope = 'body', probeMasks = false } = {}) {
  if (typeof probeMasks !== 'boolean') throw new TypeError('probeMasks must be a boolean');
  return readLayout(page, evidenceContext(context), { scope: selector(scope, 'scope'), probeMasks });
}

/** Read the resulting view around one caller-supplied same-document action.
 * The callback owns the action and readiness. No automatic clicks or retries. */
export async function readSurfaceAfter(page, { context, scope = 'body' } = {}, action) {
  if (typeof action !== 'function') throw new TypeError('action must be a function');
  return readLayout(page, evidenceContext(context), { scope: selector(scope, 'scope') }, action);
}

const present = value => typeof value === 'string' && value.trim().length > 0;

export function reviewOutcome(reply) {
  if (reply?.decision === 'defect' && present(reply.evidence)) return 'findings';
  if (reply?.decision === 'explained' && [reply.cue, reply.predicted, reply.observed, reply.comparison].every(present)) {
    return reply.predicted === reply.observed ? 'explained' : 'findings';
  }
  return 'inconclusive';
}

/** Reconcile the original view with the reader's own questions and completed
 * observations. Without answers this produces the open questions for review.
 * The caller supplies evidence, including the same outcome vocabulary on both sides. */
export function reviewSurface(view, answer = () => undefined, concerns = []) {
  if (!Array.isArray(view?.review) || !Number.isSafeInteger(view.omitted) || view.omitted < 0
    || !Array.isArray(concerns)) throw new TypeError('expected a surface reading and an array of concerns');
  const context = evidenceContext(view.context);
  const questions = [...view.review, ...concerns];
  if (!view.review.some(q => q.kind === 'task')) questions.unshift({ kind: 'task',
    question: 'From the whole view, what can the user decide? Test the closest alternative.' });
  if (view.omitted) questions.push({ kind: 'omitted', count: view.omitted,
    question: 'What did a narrower or direct inspection of the remaining candidates establish?' });
  const report = { findings: [], inconclusive: [], explained: [] };
  for (const question of questions) {
    if (!present(question?.question)) throw new TypeError('each surface question needs text');
    const reply = answer(question, context);
    report[reviewOutcome(reply)].push({ ...question, reply });
  }
  return { context, pass: !report.findings.length && !report.inconclusive.length, ...report };
}

async function completeSurface(page, view, scope, snapshot) {
  // Compare before any active probe. Group equal readings in the question but
  // retain each mark and label locator so a reviewer can check every pairing.
  const marks = await readInlineMarks(page, { scope });
  view.inlineMarks = marks.review;
  view.omitted += marks.omitted;
  if (marks.review.length) {
    const groups = new Map();
    for (const { atPx, boxOffsetPx, artworkOffsetPx, gaps } of marks.review) {
      const evidence = { boxOffsetPx, artworkOffsetPx, gaps };
      const key = JSON.stringify(evidence);
      if (!groups.has(key)) groups.set(key, { ...evidence, atPx: [] });
      groups.get(key).atPx.push(atPx);
    }
    view.review.push({ kind: 'inline-marks',
      question: 'Do the marks sit consistently beside their letters across views? Compare offsets below H and x, then inspect the artwork.',
      groups: [...groups.values()] });
  }
  const { paths, flatControls, omitted } = await inspectBoundaries(page, scope);
  view.omitted += omitted;
  if (paths.length || flatControls) view.review.push({ kind: 'pointer-paths',
    question: 'Follow the response across a gap or the outer mark and back. Which controls have no area? Check against the data.',
    paths, flatControls });
  let probes = 0;
  for (const [index, port] of view.scrollports.entries()) {
    if (!port.maskOnScrollBox) continue;
    for (const [axis, gap] of [['x', port.horizontalGutter], ['y', port.verticalGutter]]) {
      if (gap === undefined) continue;
      const observation = { kind: 'scrollbar-mask', question: 'Does the mask change the scrollbar strip?', target: port.target,
        axis, gap, paint: 'unmeasured' };
      view.review.push(observation);
      if (!snapshot || gap < 2 || probes >= 3) continue;
      probes++;
      const { compareStrip } = await import('./scrollbar.mjs');
      const box = await snapshot.evaluateHandle(({ boxes }, i) => boxes[i], index);
      try {
        Object.assign(observation, await compareStrip(page, box, port.selector, axis));
      } finally { await box.dispose(); }
    }
  }
  return view;
}

async function readLayout(page, provenance, options, action) {
  const inspect = ({ targets, declared, scope, probeMasks, capture, before }) => {
    const SKIP = new Set(['SCRIPT', 'STYLE', 'TEMPLATE', 'NOSCRIPT', 'TITLE']);
    // Named forms can hide document methods and even activeElement.
    // Named fields can do the same to their form.
    const doc = Document.prototype;
    const html = Reflect.get(doc, 'documentElement', document);
    const body = Reflect.get(doc, 'body', document);
    const active = Reflect.get(doc, 'activeElement', document);
    const elementAt = (x, y) => doc.elementFromPoint.call(document, x, y);
    const stackAt = (x, y) => doc.elementsFromPoint.call(document, x, y);
    const bounds = node => Element.prototype.getBoundingClientRect.call(node);
    const closest = (node, query) => Element.prototype.closest.call(node, query);
    const contains = (element, node) => Node.prototype.contains.call(element, node);
    const one = (selector) => {
      const matches = doc.querySelectorAll.call(document, selector);
      if (matches.length !== 1) throw new Error(`Expected one target: ${selector}; got ${matches.length}`);
      return matches[0];
    };
    const ancestors = function* (node, includeSelf = false) {
      const first = includeSelf && node instanceof Element ? node : node.parentElement;
      for (let element = first; element && element !== html;
        element = element.parentElement) yield element;
    };
    const hidesX = (style) => style.overflowX !== 'visible';
    const hidesY = (style) => style.overflowY !== 'visible';
    // Overflow does not apply to inline boxes or to elements without a box.
    const boxed = (style) => style.display !== 'inline' && style.display !== 'contents';
    const clientBox = (element) => {
      const rect = bounds(element);
      const left = rect.left + element.clientLeft;
      const top = rect.top + element.clientTop;
      return { left, top, right: left + element.clientWidth, bottom: top + element.clientHeight };
    };
    const zeroClip = (style) => {
      if (style.position !== 'absolute' && style.position !== 'fixed') return false;
      const match = /^rect\((.*)\)$/.exec(style.clip);
      if (!match) return false;
      const [top, right, bottom, left] = match[1].split(/[\s,]+/).map(parseFloat);
      if ([top, right, bottom, left].some(Number.isNaN)) return false;
      return right <= left || bottom <= top;
    };
    // The screen-reader-only pattern and collapsed clip boxes hide the whole node.
    const concealed = (node) => {
      for (const element of ancestors(node, true)) {
        const style = getComputedStyle(element);
        if (zeroClip(style) || style.clipPath === 'inset(50%)') return true;
        if (boxed(style) && ((hidesX(style) && element.clientWidth <= 2)
          || (hidesY(style) && element.clientHeight <= 2))) return true;
      }
      return false;
    };
    const rendered = (node) => {
      const parent = node.parentElement;
      if (!node.data.trim() || !parent || SKIP.has(parent.tagName)) return false;
      if (getComputedStyle(parent).visibility !== 'visible') return false;
      let box = parent;
      while (box && getComputedStyle(box).display === 'contents') box = box.parentElement;
      return !!box && box.checkVisibility({ opacityProperty: true }) && !concealed(node);
    };
    const textRects = (node, start = node.data.search(/\S/), end = node.data.trimEnd().length) => {
      const range = doc.createRange.call(document);
      range.setStart(node, start);
      range.setEnd(node, end);
      return Array.from(range.getClientRects()).filter((rect) => rect.width > 0.5 && rect.height > 0.5);
    };
    const clippingFrame = (rect, node, focusedCommand = false) => {
      for (const element of ancestors(node)) {
        const style = getComputedStyle(element);
        if (!boxed(style)) continue;
        const box = clientBox(element);
        if (hidesX(style) && ((focusedCommand && box.right - box.left <= 2) ||
            Math.min(rect.right, box.right) - Math.max(rect.left, box.left) < 1))
          return { box, axis: 'x', overflow: style.overflowX };
        if (hidesY(style) && ((focusedCommand && box.bottom - box.top <= 2) ||
            Math.min(rect.bottom, box.bottom) - Math.max(rect.top, box.top) < 1))
          return { box, axis: 'y', overflow: style.overflowY };
      }
      return null;
    };
    const clippedAway = (rect, node) => clippingFrame(rect, node) !== null;
    // At fractional overflow integer widths can agree. Chromium exposes the
    // original run followed by the shorter fragment left beside the ellipsis.
    // Use this positive evidence in viewport coordinates. Computed padding is
    // in layout coordinates and can differ even on a perfectly fitting label.
    const shortened = (rects) => rects.some((full, i) => {
      const part = rects[i + 1];
      return part && part.top === full.top && part.bottom === full.bottom && part.width < full.width
        && (part.left === full.left || part.right === full.right);
    });
    const textBoundary = (element, style, includeScrolling) => {
      if (!boxed(style)) return;
      const clips = (value) => value === 'hidden' || value === 'clip';
      const x = includeScrolling ? hidesX(style) : clips(style.overflowX);
      const y = includeScrolling ? hidesY(style) : clips(style.overflowY);
      const ellipsis = x && style.textOverflow === 'ellipsis' && style.writingMode === 'horizontal-tb';
      const wide = x && element.scrollWidth > element.clientWidth + 1;
      const tall = y && element.scrollHeight > element.clientHeight + 1;
      if (!ellipsis && !wide && !tall) return;
      const box = clientBox(element);
      return (rects) => (ellipsis && shortened(rects)) || rects.some((r) =>
        (wide && (r.left < box.left - 1 || r.right > box.right + 1)) ||
        (tall && (r.top < box.top - 1 || r.bottom > box.bottom + 1)));
    };
    const cut = (node, rects) => {
      for (const element of ancestors(node)) {
        const exceeds = textBoundary(element, getComputedStyle(element), true);
        if (exceeds?.(rects)) return true;
      }
      return false;
    };
    // Rects of one line overlap vertically by at least half the shorter one.
    const mergeLines = (rects) => {
      const lines = [];
      for (const rect of [...rects].sort((a, b) => a.top - b.top)) {
        const line = lines.find((item) => Math.min(item.bottom, rect.bottom) - Math.max(item.top, rect.top)
          >= Math.min(item.bottom - item.top, rect.height) / 2);
        if (line) {
          line.left = Math.min(line.left, rect.left); line.right = Math.max(line.right, rect.right);
          line.top = Math.min(line.top, rect.top); line.bottom = Math.max(line.bottom, rect.bottom);
        } else lines.push({ left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom });
      }
      return lines.sort((a, b) => a.top - b.top)
        .map((line) => ({ x: line.left, y: line.top, width: line.right - line.left, height: line.bottom - line.top }));
    };
    const inView = (rect) => rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth;
    const visibleText = function* (element) {
      const walker = doc.createTreeWalker.call(document, element, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (!rendered(node)) continue;
        const rects = textRects(node);
        const shown = rects.filter((r) => (!scope || inView(r)) && !clippedAway(r, node));
        if (shown.length) yield { node, rects, shown };
      }
    };
    const measure = (element) => {
      const visible = [];
      const clipped = { overflow: false, ellipsis: false, nowrap: false, lineClamp: false };
      const styles = { ellipsis: false, nowrap: false, lineClamp: false };
      for (const { node, rects, shown } of visibleText(element)) {
        visible.push(...shown);
        const parentStyle = getComputedStyle(node.parentElement);
        const style = { ellipsis: false, lineClamp: false,
          nowrap: parentStyle.textWrapMode === 'nowrap' || /^(nowrap|pre)$/.test(parentStyle.whiteSpace) };
        // text-overflow and line-clamp act on the block container that holds the text.
        for (let box = node.parentElement; box; box = box.parentElement) {
          const boxStyle = getComputedStyle(box);
          if (boxStyle.textOverflow === 'ellipsis' && hidesX(boxStyle)) style.ellipsis = true;
          if ([boxStyle.webkitLineClamp, boxStyle.lineClamp].some((value) => value && value !== 'none')) style.lineClamp = true;
          if ((box === element || !contains(element, box)) && boxed(boxStyle)) break;
        }
        const isCut = cut(node, rects);
        if (isCut) clipped.overflow = true;
        for (const name of Object.keys(styles)) {
          if (!style[name]) continue;
          styles[name] = true;
          if (isCut) clipped[name] = true;
        }
      }
      const lines = mergeLines(visible);
      const box = bounds(element);
      return {
        rect: { x: box.x, y: box.y, width: box.width, height: box.height },
        lines,
        firstLine: lines.length ? { x: lines[0].x, centerY: lines[0].y + lines[0].height / 2 } : null,
        clipped,
        ...(declared ? { declared: styles } : {}),
      };
    };
    const viewport = { width: innerWidth, height: innerHeight };
    if (targets) {
      const entries = Object.entries(targets).map(([name, selector]) => [name, { selector, ...measure(one(selector)) }]);
      return { viewport, targets: Object.fromEntries(entries) };
    }

    const root = one(scope);
    // Keep only counts and sample positions. The page's words, URLs, numbers and
    // input values are not needed to choose a question. A signal is not a failure.
    const signals = {};
    const note = (kind, rect) => {
      const group = signals[kind] ??= { count: 0, atPx: [] };
      group.atPx[Math.min(group.count++, 2)] = [Math.round(rect.left), Math.round(rect.top)];
    };
    const controlRoles = [
      ['choices', 'select,input:is([type=checkbox],[type=radio]),[role=checkbox],[role=radio],[role=switch],[role=option],[role=tab],[aria-pressed]'],
      ['links', 'a[href],[role=link]'],
      ['actions', 'button,summary,[role=button],[role=menuitem],input:is([type=submit],[type=reset],[type=button],[type=image])'],
      ['fields', 'input,textarea,[role=textbox],[role=combobox],[contenteditable]:not([contenteditable=false])'],
    ];
    const roles = [
      ...controlRoles,
      ['feedback', 'output,[role=status],[role=alert],[aria-live]:not([aria-live=off]),[aria-busy=true]'],
      ['readings', 'meter,progress,[role=meter],[role=progressbar]'],
    ];
    const questions = {
      cutText: 'Can you tell the alternatives apart with this much text visible?',
      readings: 'Do the units, marks and warnings agree with the source, including unknowns?',
      choices: 'Does the selection match the scope of the operation?',
      fields: 'What input survives failure? After each safe exit, reopen the same item before typing. What returned?',
      implicitSubmit: 'The first submit button is hidden. On separate test copies, does Enter in the field do the same thing as the visible button?',
      submitOrder: 'This form has several submit buttons. On separate test copies, compare Enter in this field with the intended button. Which action runs and what changes?',
      actions: 'What should change on which object, and what must stay put?',
      links: 'Where do you land and what is restored on return?',
      feedback: 'Can the user tell the action was accepted? Does the summary match each result during work and after recovery?',
    };
    // The form owner can be outside the subtree. form.elements omits image
    // submitters, so establish the first button in document order once.
    let submitQuestions;
    const submitQuestion = field => {
      if (!field.form || field.matches(':disabled,[readonly]') ||
          !['text', 'search', 'tel', 'url', 'email', 'password', 'number'].includes(field.type)) return;
      if (!submitQuestions) {
        submitQuestions = new Map();
        const firstVisible = new Map();
        for (const button of doc.querySelectorAll.call(document, 'button,input[type=submit],input[type=image]')) {
          const form = button.form;
          if (!form || submitQuestions.has(form) || !['submit', 'image'].includes(button.type)) continue;
          const visible = button.checkVisibility({ opacityProperty: true, visibilityProperty: true });
          // Enter can activate an inert default or stop at a disabled one.
          // For a later action, exclude inert controls, including a select's
          // picker button even if its type property says submit.
          if (!firstVisible.has(form)) {
            if (button.matches(':default')) firstVisible.set(form, visible);
          } else if (visible && !button.matches(':disabled') &&
                     !closest(button, '[inert], select > button:first-child')) {
            submitQuestions.set(form, firstVisible.get(form) ? 'submitOrder' : 'implicitSubmit');
          }
        }
      }
      return submitQuestions.get(field.form);
    };
    const clippedText = (element, style) => {
      const exceeds = textBoundary(element, style, false);
      if (!exceeds) return false;
      for (const { rects } of visibleText(element)) {
        if (exceeds(rects)) return true;
      }
      return false;
    };
    const reading = /\p{Nd}\s*[%％٪\p{Sc}]|\p{Sc}\s*\p{Nd}/gu;
    const hasReading = (element) => {
      if (element.isContentEditable || element.matches('input,textarea,option,script,style,noscript,template')) return false;
      for (const child of element.childNodes) {
        if (child.nodeType !== Node.TEXT_NODE) continue;
        // A visible prefix does not establish that the amount is visible.
        // Leave ambiguous clipped runs to cutText, even if the DOM has the value.
        let checked = false;
        for (const match of child.data.matchAll(reading)) {
          if (!checked && (!rendered(child) || cut(child, textRects(child)))) break;
          checked = true;
          const parts = textRects(child, match.index, match.index + match[0].length);
          if (parts.length && parts.every((r) => inView(r) && !clippedAway(r, child))) return true;
        }
      }
      return false;
    };
    // Generate a text-free path without interpolating classes or a caller selector into CSS.
    const path = (element) => {
      const parts = [];
      for (let e = element; e.parentElement; e = e.parentElement) {
        parts.unshift(':nth-child(' + (Array.prototype.indexOf.call(e.parentElement.children, e) + 1) + ')');
      }
      return ':root > ' + parts.join(' > ');
    };
    const edges = [], scrollports = [], boxes = [], review = [];
    // Measure a row group in its own scroller. A sticky header or a summary can
    // cover the last row even when its rectangle fits exactly inside the box.
    const inspectRows = (element, target) => {
      const row = 'tbody > tr,ul > li,ol > li,[role=row],[role=listitem],[role=option]';
      const group = element.querySelector(row)?.parentElement;
      if (!group) return;
      for (let e = group; e !== element; e = e.parentElement) {
        if (e.scrollHeight > e.clientHeight && ['auto', 'scroll'].includes(getComputedStyle(e).overflowY)) return;
      }
      const frame = clientBox(element);
      const rows = { measured: 0, inReach: 0 };
      for (const item of group.children) {
        if (!item.matches(row) || !item.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
        const r = bounds(item);
        if (r.height < 2 || r.width < 1) continue;
        rows.measured++;
        if (r.top < frame.top - 0.5 || r.bottom > frame.bottom + 0.5) continue;
        const x = (Math.max(0, frame.left, r.left) + Math.min(innerWidth, frame.right, r.right)) / 2;
        if ([r.top + 1, r.bottom - 1].every((y) => contains(item, elementAt(x, y)))) rows.inReach++;
      }
      if (!rows.measured) return;
      // The immediately enclosing box can be a short wrapper around the list itself.
      // Include the larger frames where other panes compete for the same height.
      const frameHeightsPx = [element.clientHeight];
      for (const outer of ancestors(element)) {
        if (!contains(root, outer) || frameHeightsPx.length === 5) break;
        if (outer.clientHeight > frameHeightsPx.at(-1)) frameHeightsPx.push(outer.clientHeight);
      }
      review.push({ kind: 'row-capacity', question: 'How much of the surrounding panel is available to these rows on entry? What takes the rest?',
        target, rows, frameHeight: element.clientHeight, contentHeight: element.scrollHeight,
        parentHeight: element.parentElement?.clientHeight, frameHeightsPx });
    };
    let omitted = 0;
    const siblings = new Map();
    let panelCount = 0;
    const panel = 'section,article,figure,[role=region],[role=figure]';
    const titleOrChart = 'h1,h2,h3,h4,h5,h6,[role=heading],figcaption,figure,canvas,table';
    const landmarks = 'h1,h2,h3,h4,h5,h6,[role=heading],[role=toolbar],[role=radiogroup],[role=tablist],' +
      '[aria-current]:not([aria-current=false]),[aria-selected=true],legend,figcaption,caption';
    const number = (value) => Math.round(value * 100) / 100;
    // Compare the face of each option before consulting its accessible name or
    // destination. Keep all words and artwork keys inside this page evaluation.
    const peers = [], switchers = new Map();
    const region = 'header,footer,main,aside,nav,section,article,form,dialog,fieldset,[role=region],' +
      '[role=dialog],[role=toolbar],[role=tablist],[role=listbox],[role=radiogroup],[role=navigation]';
    const reach = 6 * parseFloat(getComputedStyle(html).fontSize);
    const near = (a, b) => Math.max(a.left - b.right, b.left - a.right,
      a.top - b.bottom, b.top - a.bottom) <= reach;
    const position = r => [number(r.left), number(r.top)];
    // A follow-up Playwright action can scroll away the obstruction. Sample
    // the current stack, including layers outside a narrowed inspection.
    const currentItem = '[aria-current]:not([aria-current=false]),[aria-selected=true],[aria-pressed=true],[aria-checked=true]';
    const dialogs = 'dialog[open],[role=dialog],[role=alertdialog]';
    const layer = dialogs + ',[role=menu],[role=listbox],:popover-open';
    // An ARIA dialog can have a separate backdrop. Only narrow the point
    // sample when focus is actually inside the modal. A popup it opens may
    // live elsewhere in the DOM.
    const modal = active && closest(active, `dialog:modal,:is(${dialogs})[aria-modal=true]`);
    const portalRoots = new Set();
    if (modal) {
      const links = ['aria-controls', 'aria-owns', 'popovertarget'];
      const selector = links.map(name => '[' + name + ']').join(',');
      const owners = Element.prototype.querySelectorAll.call(modal, selector);
      for (const owner of [modal, ...owners]) {
        for (const name of links) {
          const ids = Element.prototype.getAttribute.call(owner, name);
          for (const id of ids?.match(/\S+/g) ?? []) {
            const node = doc.getElementById.call(document, id);
            if (node && !contains(node, modal)) portalRoots.add(node);
          }
        }
      }
    }
    const behindModal = element => {
      if (!modal || contains(modal, element)) return false;
      for (const node of ancestors(element, true)) if (portalRoots.has(node)) return false;
      return true;
    };
    const activation = 'label,a[href],button,summary,input,select,textarea,audio[controls],video[controls]';
    const questionsAtPoints = [];
    // Keep these nodes in the page only. A different control at the former
    // point might come later in the walk, or be reached through its label.
    const controls = before && new Set();
    const moves = new Map();
    const remaining = { focus: 1, current: 32, control: 128 };
    const clippedRemaining = { ...remaining };
    const disabledRemaining = capture && { ...remaining };
    let disabledOmitted = 0;
    // Components can use labels and control for application state. Read
    // browser associations without invoking a component's own getters.
    const controlOf = node => node instanceof HTMLLabelElement
      ? Reflect.get(HTMLLabelElement.prototype, 'control', node) : node;
    const receives = (element, receiver) => receiver && (contains(element, receiver) ||
      controlOf(closest(receiver, activation)) === element);
    const inPopup = (element, receiver) => {
      const popup = receiver && closest(receiver, layer);
      return popup && !contains(popup, element);
    };
    // Keep references only in the page for the duration of this action. A
    // replacement in the same list slot is not evidence that an item moved.
    const points = capture && new Map();
    const scroll = capture && new Map();
    const sameView = before && before.viewport.width === innerWidth && before.viewport.height === innerHeight &&
      before.x === scrollX && before.y === scrollY;
    const unscrolled = element => {
      for (const e of ancestors(element)) {
        const [left, top] = before.scroll.get(e) ?? [0, 0];
        if (e.scrollLeft !== left || e.scrollTop !== top) return false;
      }
      return true;
    };
    const hasVisibleLabel = element => {
      for (const label of doc.getElementsByTagName.call(document, 'label')) {
        if (controlOf(label) !== element) continue;
        const rect = bounds(label);
        if (rect.width > 2 && rect.height > 2 && inView(rect) &&
            label.checkVisibility({ opacityProperty: true, visibilityProperty: true }) &&
            !concealed(label) && !clippedAway(rect, label)) return true;
      }
      return false;
    };
    // A keyboard command can ignore the pointer or sit in an aria-hidden
    // region. A missed hit alone says nothing about its visible area.
    // Ask the browser only about that one stop, after the synchronous scan.
    let pendingClip;
    const observeClip = ({ element, rect }) => {
      // A component may reveal its frame on the same turn while the
      // command itself keeps exactly the same position.
      const placement = () => [...ancestors(element, true)].flatMap(node => {
        const { left, top, right, bottom } = clientBox(node);
        const style = getComputedStyle(node);
        return [node, left, top, right, bottom, style.position, style.transform, style.contain,
          style.overflowX, style.overflowY, style.overflowClipMargin, style.clipPath, style.pointerEvents];
      });
      const initial = placement();
      let observer, cancel, entry;
      const ready = new Promise(resolve => {
        cancel = () => resolve(false);
        try {
          observer = new IntersectionObserver(entries => {
            entry = entries[0];
            resolve(!!entry);
          });
          observer.observe(element);
        } catch {
          // A missing or restricted observer leaves this one stop unmeasured.
          cancel();
        }
      });
      const result = received => {
        cancel();
        observer?.disconnect();
        if (!received || !entry || !element.isConnected ||
            Reflect.get(doc, 'activeElement', document) !== element || !element.matches(':focus-visible')) return;
        const current = placement();
        if (initial.length !== current.length || initial.some((v, i) => v !== current[i])) return;
        const unchanged = box => ['left', 'top', 'width', 'height'].every(
          key => Math.abs(box[key] - rect[key]) < 0.5);
        if (!unchanged(entry.boundingClientRect) || !unchanged(bounds(element))) return;
        // Edge contact can set isIntersecting even with zero area.
        return entry.intersectionRect.width === 0 || entry.intersectionRect.height === 0;
      };
      return { ready, result };
    };
    const inspectTarget = (element, rect, style, basis, clip, control, focusedCommand) => {
      if (clip && !['hidden', 'clip'].includes(clip.overflow)) return;
      // Remember existing clips behind a modal so closing it cannot
      // manufacture a new loss. They use a separate sample from hits.
      if (!(capture && clip) && behindModal(element)) return;
      const ignoresPointer = style.pointerEvents === 'none';
      if ((ignoresPointer && !focusedCommand) || closest(element, '[inert]')) return;
      // Entering a valid value may enable a visible command and move it
      // away from the point the user was about to press.
      const disabled = element.matches(':disabled') || !!closest(element, '[aria-disabled=true]');
      if (disabled && (!capture || clip)) return;
      const x = rect.left + rect.width / 2, y = rect.top + rect.height / 2;
      if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return;
      const budget = disabled ? disabledRemaining : clip ? clippedRemaining : remaining;
      if (budget[basis]-- <= 0) {
        if (disabled) disabledOmitted++;
        else omitted++;
        return;
      }
      const receiver = elementAt(x, y);
      const hit = !!receives(element, receiver);
      const hidden = (capture || before || clip) && closest(element, '[aria-hidden=true],[hidden]');
      if (capture) {
        if (hidden) return;
        for (const e of ancestors(element)) {
          if (scroll.has(e)) break;
          scroll.set(e, [e.scrollLeft, e.scrollTop]);
        }
        points.set(element, { x, y, hit, clipped: !!clip, disabled });
        return;
      }
      const previous = before?.points.get(element);
      const pointPx = [number(x), number(y)];
      if (clip) {
        // A collapsed section may have been closed all along. Keyboard
        // focus on its command is evidence independent of a layout change.
        const newlyClipped = sameView && !previous?.clipped && (previous || !before.omitted) &&
          unscrolled(element);
        if (!focusedCommand && (hidden || !newlyClipped)) return;
        if (hit || stackAt(x, y).includes(element) || (hidden && closest(element, '[hidden]'))) return;
        const question = { kind: 'clipped-target', basis, pointPx, axis: clip.axis,
          atPx: [position(rect), position(clip.box)],
          question: focusedCommand
            ? 'The focused command is clipped. Can a keyboard user see which action is ready, here or on a visible equivalent?'
            : 'A control lies outside its clipping frame. Is it meant to be available now? Check how to reach it with a pointer and a keyboard.' };
        if (ignoresPointer || hidden) pendingClip = { element, rect, question };
        else questionsAtPoints.push(question);
        return;
      }
      if (sameView && !hidden && control) controls.add(element);
      if (sameView && !hidden && previous?.hit && !previous.clipped &&
          (previous.x !== x || previous.y !== y) && unscrolled(element)) {
        const oldHit = elementAt(previous.x, previous.y);
        if (!receives(element, oldHit) && !inPopup(element, oldHit)) {
          const question = { kind: 'moved-target', basis, count: 1,
            pointPx: [number(previous.x), number(previous.y)], nowPx: pointPx, nowHits: hit,
            wasDisabled: previous.disabled,
            question: 'The previous center no longer hits this control. Would the next press miss or select something else? Compare both points on safe data.' };
          moves.set(question, { element, oldHit });
          questionsAtPoints.push(question);
        }
      }
      // A clipped or inert background is absent at the point. A child or
      // associated label can activate the original control.
      if (!receiver || hit ||
          !stackAt(x, y).includes(element)) return;
      if (inPopup(element, receiver)) return;
      questionsAtPoints.push({ kind: 'covered-target', basis, pointPx,
        atPx: [position(rect), position(bounds(receiver))],
        question: 'Another layer receives this point. Before scrolling, which control should respond? Check the view and the actual effect on safe data.' });
    };
    let comparisons = 0;
    const askPair = (kind, basis, a, b, question) => {
      if (comparisons++ >= 8) { omitted++; return; }
      review.push({ kind, basis, atPx: [position(a), position(b)], question });
    };
    const drawing = element => {
      const parts = [];
      for (const mark of element.querySelectorAll('img,svg :is(path,use,line,polyline,polygon,circle,rect,ellipse)')) {
        const style = getComputedStyle(mark);
        const r = bounds(mark);
        if (style.visibility !== 'visible' || !mark.checkVisibility({ opacityProperty: true })
          || !inView(r) || concealed(mark) || closest(mark, 'defs,clipPath,mask,symbol')) continue;
        const shape = mark.currentSrc || mark.href?.baseVal || (mark.localName === 'path' && style.d) ||
          mark.getAttribute('points') || ['x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry', 'width', 'height']
            .map(key => mark.getAttribute(key));
        parts.push([mark.localName, shape, style.transform]);
      }
      return parts.length ? JSON.stringify(parts) : '';
    };
    // A clipped title may share visible metadata with another option. Only
    // ask if every differing run starts to diverge outside both boxes.
    const hiddenDifference = (a, b) => {
      if (!a.clipped || !b.clipped || a.clipped.length !== b.clipped.length) return false;
      return a.clipped.every(({ node: left }, index) => {
        const right = b.clipped[index].node;
        if (left.data === right.data) return true;
        let i = 0;
        while (i < left.length && left.data[i] === right.data[i]) i++;
        return i > 0 && [left, right].every(node => i < node.length && cut(node, textRects(node, i, i + 1)));
      });
    };
    // Exempt the usual row action only when the row actually supplies a
    // separate visible label. A list can itself be the set of options.
    const rowOf = element => {
      const row = closest(element, 'li,tr,[role=row],[role=listitem]');
      if (row && row !== element) {
        for (const { node } of visibleText(row)) if (!contains(element, node)) return row;
      }
    };
    // A range can have geometry while its ink matches the solid background.
    // Leave images, translucent layers and effects for a painted comparison.
    const sameInk = ({ node }) => {
      const ink = getComputedStyle(node.parentElement);
      if (ink.textShadow !== 'none' || ink.color !== ink.webkitTextFillColor) return false;
      for (const box of ancestors(node)) {
        const style = getComputedStyle(box);
        if (style.backgroundImage !== 'none') return false;
        if (style.backgroundColor !== 'rgba(0, 0, 0, 0)') {
          return style.backgroundColor.startsWith('rgb(') && ink.color === style.backgroundColor;
        }
      }
      return false;
    };
    const repeats = [], compared = new Map();
    const compareOption = (element, rect, signal, style) => {
      if (closest(element, ':disabled,[inert],[aria-disabled=true]') || element.isContentEditable) return;
      if (peers.length >= 96) { omitted++; return; }
      const feedback = signal === 'feedback';
      const content = [...visibleText(element)];
      if (!content.length && element.matches('input:is([type=radio],[type=checkbox])')) {
        for (const caption of Reflect.get(HTMLInputElement.prototype, 'labels', element)) {
          content.push(...visibleText(caption));
        }
      }
      const runs = content.filter(run => !sameInk(run));
      const label = runs.map(({ node }) => node.data).join('').replace(/\s+/gu, ' ').trim();
      const icon = feedback || label ? '' : drawing(element);
      if (!feedback) {
        const group = closest(element, 'nav,[role=navigation],[role=tablist],[role=toolbar],[role=radiogroup]');
        if (group && contains(root, group)) {
          if (!switchers.has(group)) switchers.set(group, []);
          switchers.get(group).push([style.font, style.color, style.backgroundColor, style.borderRadius]);
        }
      }
      const row = (signal === 'links' || signal === 'actions') && rowOf(element);
      const clipped = runs.length <= 8 && runs.some(run => cut(run.node, run.rects)) ? runs : null;
      const owner = closest(element, region);
      const choice = signal === 'choices';
      const current = { element, rect, feedback, label, icon, row, clipped, owner, choice };
      if (label || icon) {
        for (let i = peers.length - 1; i >= 0; i--) {
          const other = peers[i];
          if (other.feedback !== feedback || contains(other.element, element)) continue;
          // Separate parts of a view can compete across the full viewport.
          if (other.owner === owner && !(choice && other.choice) && !near(other.rect, rect)) continue;
          if (!feedback && row && other.row && other.row !== row && other.row.parentElement === row.parentElement) continue;
          let basis;
          if (label && label === other.label) basis = 'label';
          else if (icon && icon === other.icon) basis = 'artwork';
          else if (hiddenDifference(other, current)) basis = 'clipped';
          if (!basis) continue;
          const pair = feedback ? ['repeated-feedback', basis, other.rect, rect,
            'Which result belongs to which object? Change just one and compare both messages.']
            : ['competing-controls', basis, other.rect, rect,
              'How can you tell these apart? Predict and check each target, result and what stays in place.'];
          if (!compared.has(owner)) compared.set(owner, new Set());
          const key = JSON.stringify([feedback, basis, label || icon]);
          if (compared.get(owner).has(key)) repeats.push(pair);
          else {
            compared.get(owner).add(key);
            askPair(...pair);
          }
          break;
        }
      }
      peers.push(current);
    };
    // Repeated bare numbers need context even when no unit is present to
    // trigger the amount detector. Sample one pair per table or term list.
    const values = new Map();
    const compareValues = element => {
      const group = closest(element, 'table,dl,[role=table],[role=grid]');
      if (!group || values.get(group) === null || element.childNodes.length !== 1) return;
      const node = element.firstChild;
      if (node.nodeType !== Node.TEXT_NODE) return;
      const value = node.data.trim();
      if (!/^[+−-]?\p{Nd}+(?:[.,\s]\p{Nd}+)*$/u.test(value)) return;
      const column = element.cellIndex ?? element.getAttribute('aria-colindex') ?? element.localName;
      if (!values.has(group)) values.set(group, new Map());
      const columns = values.get(group);
      if (!columns.has(column)) columns.set(column, new Map());
      const samples = columns.get(column);
      const first = samples.get(value);
      samples.set(value, node);
      // Check paint geometry only after the text comparison found a pair.
      if (!first || ![first, node].every(n => {
        if (!rendered(n)) return false;
        const rects = textRects(n);
        return rects.some(r => inView(r) && !clippedAway(r, n)) && !cut(n, rects);
      })) return;
      askPair('repeated-readings', 'number', bounds(first.parentElement), bounds(element),
        'What does each number measure? Check units and ownership in the headings and against the source.');
      values.set(group, null);
    };
    // Sample the same mark in repeated rows, or two explicitly opposed states
    // in one group. Paint can carry meaning even on noninteractive text.
    const cueGroups = new Map(), pendingCues = [];
    const sides = ['Top', 'Right', 'Bottom', 'Left'];
    const paintColor = color => /^(?:rgba\(.*?, |.* \/ )0\)$/.test(color) ? '' : color;
    const stateKeys = ['aria-selected', 'aria-pressed', 'aria-checked', 'aria-expanded', 'aria-current'];
    const cueStyle = ['fontWeight', 'fontStyle', 'fontSize', 'fontFamily', 'textDecorationLine',
      'borderStyle', 'borderWidth', 'borderRadius', 'outlineStyle', 'outlineWidth', 'boxShadow',
      'textShadow', 'transform', 'padding'];
    let cueCount = 0;
    const compareCues = (element, rect, style) => {
      if (element.childElementCount || element === root || !element.firstChild ||
          element.matches('input,select,textarea,option') || style.backgroundImage !== 'none') return;
      const states = stateKeys.filter(key => element.hasAttribute(key));
      if (!states.length && !element.matches('span,td,li,dd,mark,time,[role=cell],[role=gridcell]')) return;
      const row = closest(element, 'tr,[role=row],article,li,dl');
      const family = (!states.length && row && contains(root, row) && row !== root) ? row.parentElement : element.parentElement;
      if (cueGroups.get(family) === null) return;
      const label = element.textContent.trim().replace(/\s+/gu, ' ');
      if (!label || label.length > 80 || style.visibility !== 'visible') return;
      if (!element.checkVisibility({ opacityProperty: true }) || concealed(element) || clippedAway(rect, element)) return;
      if (cueCount++ >= 256) { omitted++; return; }
      if (!['::before', '::after'].every(p => ['none', 'normal'].includes(getComputedStyle(element, p).content))) return;
      const run = visibleText(element).next().value;
      const ink = paintColor(style.webkitTextFillColor || style.color);
      if (!ink || !run || sameInk(run) || cut(run.node, run.rects)) return;
      const key = JSON.stringify([element.localName, element.getAttribute('role'),
        ...cueStyle.map(name => style[name])]);
      const paint = [ink, paintColor(style.backgroundColor), ...sides.map(side =>
        parseFloat(style[`border${side}Width`]) ? paintColor(style[`border${side}Color`]) : '')].join('|');
      if (!cueGroups.has(family)) cueGroups.set(family, new Map());
      const samples = cueGroups.get(family);
      for (const state of [...states, null]) {
        const index = key + (state || '=' + label);
        const value = state ? element.getAttribute(state) : paint;
        const first = samples.get(index);
        if (!first) samples.set(index, { value, paint, rect });
        if (!first || first.value === value) continue;
        pendingCues.push([first.paint === paint ? 'state' : 'paint', first.rect, rect]);
        cueGroups.set(family, null);
        break;
      }
    };
    const compareSwitchers = () => {
      const previous = [];
      for (const [group, styles] of switchers) {
        if (styles.length < 2) continue;
        const rect = bounds(group);
        const key = JSON.stringify([...new Set(styles.map(s => JSON.stringify(s)))].sort());
        const other = previous.find(p => p.key === key && near(p.rect, rect) && !contains(p.group, group));
        if (other) askPair('similar-groups', 'style', other.rect, rect,
          'Which area does each set of options change? What distinguishes navigation from a local change?');
        previous.push({ group, rect, key });
      }
    };
    const artwork = new Map();
    let sampledFrames = 0;
    const inspectArtwork = (frame, rect, style) => {
      const art = frame.lastElementChild;
      if (!art || frame === root || !['hidden', 'clip'].includes(style.overflowY)
        || !['hidden', 'clip'].includes(style.overflowX) || !boxed(style)) return;
      if (sampledFrames++ >= 64) { omitted++; return; }
      const paint = getComputedStyle(art);
      const drawing = paint.backgroundImage !== 'none' || (art.matches('[aria-hidden=true],[role=img]')
        && paint.backgroundColor !== 'rgba(0, 0, 0, 0)');
      if (!(drawing || (art instanceof HTMLImageElement && art.naturalWidth))) return;
      const image = bounds(art);
      const bottom = rect.bottom - parseFloat(style.borderBottomWidth);
      if (image.height <= 2 || !inView(image) || bottom > innerHeight || bottom <= 0
        || Math.abs(image.left - rect.left - parseFloat(style.borderLeftWidth)) > 1
        || Math.abs(rect.right - parseFloat(style.borderRightWidth) - image.right) > 1
        || !art.checkVisibility({ opacityProperty: true, visibilityProperty: true })
        || concealed(art) || clippedAway(image, art)
        || clippedAway({ left: rect.left, right: rect.right, top: bottom - 1, bottom }, frame)) return;
      const parent = frame.parentElement;
      const wrapped = parent !== root && parent.childElementCount === 1;
      const container = wrapped ? parent.parentElement : parent;
      const shape = [wrapped ? parent.localName : '', frame.localName, art.localName].join('/');
      if (!artwork.has(container)) artwork.set(container, new Map());
      const families = artwork.get(container);
      if (!families.has(shape)) families.set(shape, []);
      const family = families.get(shape);
      const gap = Math.max(0, bottom - image.bottom);
      if (!family.length || (family.length === 1 && (family[0].gap <= 1) !== (gap <= 1))) {
        family.push({ gap, at: [number(rect.left), number(rect.top)] });
      }
    };
    const candidates = function* () {
      yield root;
      const walker = doc.createTreeWalker.call(document, root, NodeFilter.SHOW_ELEMENT);
      while (walker.nextNode()) yield walker.currentNode;
    };
    for (const element of candidates()) {
      if (!(element instanceof HTMLElement)) continue;
      const rect = bounds(element);
      if (rect.width <= 2 || rect.height <= 2 || !inView(rect)) continue;
      const role = roles.find(([, selector]) => element.matches(selector));
      const signal = role?.[0];
      const control = controlRoles.includes(role);
      const basis = element === active && element !== body ? 'focus' :
        element.matches(currentItem) ? 'current' : control ? 'control' : null;
      if (capture && !basis) continue;
      const landmark = element.matches(landmarks);
      const peer = element !== root && element.matches(panel) && element.querySelector(titleOrChart);
      const wide = element.scrollWidth > element.clientWidth;
      const tall = element.scrollHeight > element.clientHeight;
      const style = getComputedStyle(element);
      if (!capture) {
        inspectArtwork(element, rect, style);
        compareCues(element, rect, style);
      }
      const mayClip = wide || tall || style.textOverflow === 'ellipsis';
      const amount = !capture && signal !== 'readings' && hasReading(element);
      if (!capture && !amount && element.matches('td,dd,[role=cell],[role=gridcell]')) compareValues(element);
      if (!landmark && !mayClip && !peer && !signal && !amount && !basis) continue;
      if (style.visibility !== 'visible' || !element.checkVisibility({ opacityProperty: true })) continue;
      const keyboard = !capture && basis === 'focus' &&
        (signal === 'actions' || signal === 'links' || element.matches('button')) &&
        element.matches(':focus-visible') && Reflect.get(HTMLElement.prototype, 'tabIndex', element) >= 0;
      const clip = clippingFrame(rect, element, keyboard);
      // An existing proxy can explain focus in a closed panel. It cannot
      // explain the loss of a visible action during the step.
      const focusedCommand = keyboard && clip && !hasVisibleLabel(element);
      if (clip && !focusedCommand && !(basis && (before || capture))) continue;
      const shown = (signal || amount || basis) && !concealed(element);
      if (basis && (shown || (clip && focusedCommand))) {
        inspectTarget(element, rect, style, basis, clip, control, focusedCommand);
      }
      if (capture || clip) continue;
      if (shown) {
        if (signal) note(signal, rect);
        if (signal === 'fields' && element.localName === 'input') {
          const question = submitQuestion(element);
          if (question) note(question, rect);
        }
        if (['links', 'actions', 'choices', 'feedback'].includes(signal)) compareOption(element, rect, signal, style);
        if (signal === 'feedback') {
          // A live region may reserve space before there is anything to read.
          const feedback = signals.feedback;
          feedback.withText = (feedback.withText ?? 0) + Number(!visibleText(element).next().done);
        }
        if (amount) note('readings', rect);
      }
      if (mayClip && !element.isContentEditable && !element.matches('input,textarea,select')
        && clippedText(element, style)) note('cutText', rect);
      const target = element.localName + (element.classList[0] ? '.' + element.classList[0] : '');
      if (peer && panelCount++ >= 64) omitted++;
      else if (peer) {
        const parent = element.parentElement;
        if (!siblings.has(parent)) siblings.set(parent, []);
        siblings.get(parent).push({ target, rect, style });
      }
      const start = { target, top: number(rect.top), left: number(rect.left), right: number(rect.right) };
      if (landmark) {
        if (edges.length < 40) {
          const first = measure(element).lines[0];
          edges.push({ ...start, textLeft: first ? number(first.x) : null,
            ...(style.direction === 'rtl' && { textRight: first ? number(first.x + first.width) : null }),
            ...(style.writingMode !== 'horizontal-tb' && { vertical: true }) });
        } else omitted++;
      }
      const x = wide && ['auto', 'scroll'].includes(style.overflowX);
      const y = tall && ['auto', 'scroll'].includes(style.overflowY);
      if (!x && !y) continue;
      if (scrollports.length === 24) { omitted++; continue; }
      const gutter = (size, a, b) => Math.max(0, number(size - parseFloat(a) - parseFloat(b)));
      const horizontal = gutter(element.offsetHeight - element.clientHeight, style.borderTopWidth, style.borderBottomWidth);
      const vertical = gutter(element.offsetWidth - element.clientWidth, style.borderLeftWidth, style.borderRightWidth);
      const mask = style.maskImage;
      if (y) inspectRows(element, target);
      if (probeMasks) boxes.push(element);
      scrollports.push({ ...start,
        frame: [element.clientWidth, element.clientHeight], content: [element.scrollWidth, element.scrollHeight],
        parentHeight: element.parentElement?.clientHeight, bottom: number(rect.bottom),
        ...(x && { horizontalGutter: horizontal }), ...(y && { verticalGutter: vertical }),
        ...(mask && mask !== 'none' && { selector: path(element),
          maskOnScrollBox: mask.includes('url(') ? 'image' : mask }),
      });
    }
    if (capture) return { points, scroll, viewport, x: scrollX, y: scrollY, omitted, disabledOmitted };
    if (before) omitted += before.omitted + before.disabledOmitted;
    let artworkPairs = 0;
    for (const families of artwork.values()) {
      for (const pair of families.values()) {
        if (pair.length < 2) continue;
        if (artworkPairs++ >= 8) { omitted++; continue; }
        review.push({ kind: 'artwork-edges',
          question: 'Where should each full-width picture end? Compare the strip below it with its peer and at another width.',
          atPx: pair.map(p => p.at), bottomGapsPx: pair.map(p => number(p.gap)) });
      }
    }
    // Measure physical neighbors. A box edge alone says nothing about a label's
    // owner or a separator painted by a pseudo-element.
    let pairs = 0;
    for (const panels of siblings.values()) {
      for (const [axis, near, far, cross, end, first, last] of [
        ['x', 'left', 'right', 'top', 'bottom', 'Left', 'Right'],
        ['y', 'top', 'bottom', 'left', 'right', 'Top', 'Bottom'],
      ]) {
        panels.sort((a, b) => a.rect[near] - b.rect[near]);
        for (const [index, a] of panels.entries()) {
          const b = panels.find(({ rect }, i) => i > index && rect[near] >= a.rect[far]
            && Math.min(a.rect[end], rect[end]) > Math.max(a.rect[cross], rect[cross]));
          if (!b) continue;
          if (pairs++ >= 8) { omitted++; continue; }
          const facing = (prefix, suffix) => [parseFloat(a.style[prefix + last + suffix]),
            parseFloat(b.style[prefix + first + suffix])].map(number);
          review.push({ kind: 'neighbors', axis,
            question: 'Which panel owns each label or action near the gap? Compare stacking and side-by-side placement.',
            targets: [a.target, b.target], fromPx: number(a.rect[far]), toPx: number(b.rect[near]),
            gapPx: number(b.rect[near] - a.rect[far]), facingBordersPx: facing('border', 'Width'),
            facingPaddingPx: facing('padding', '') });
        }
      }
    }
    // Proximity suggests which frames to compare. It cannot tell intended hierarchy.
    const nearby = 2 * parseFloat(getComputedStyle(html).fontSize);
    for (const side of ['left', 'right']) {
      const rtl = side === 'right';
      const candidates = edges.filter((e) => !e.vertical && Object.hasOwn(e, 'textRight') === rtl)
        .sort((a, b) => a[side] - b[side]);
      while (candidates.length) {
        const group = [candidates.shift()];
        while (candidates.length && candidates[0][side] - group[0][side] <= nearby) group.push(candidates.shift());
        const spread = number(group.at(-1)[side] - group[0][side]);
        if (spread <= 1) continue;
        group.sort((a, b) => a.top - b.top);
        review.push({ kind: 'frame-starts', question: 'Uneven frame starts. What visible hierarchy or confirmed rule explains each displacement?',
          side, spread, targets: group.map((e) => e.target), frames: group.map((e) => e[side]),
          offsets: group.map((e) => number(e[side] - group[0][side])),
          text: group.map((e) => rtl ? e.textRight : e.textLeft) });
      }
    }
    compareSwitchers();
    // Decorative differences must not displace a competing action or feedback.
    for (const [basis, a, b] of pendingCues) askPair('state-cues', basis, a, b,
      'Do these marks require different decisions? Which visible cue survives without color? Check the original and a neighboring state.');
    for (const pair of repeats) askPair(...pair);
    const finish = clipped => {
      if (pendingClip) {
        if (clipped === undefined) omitted++;
        else if (clipped) questionsAtPoints.push(pendingClip.question);
      }
      if (questionsAtPoints.length) {
        const priority = { focus: 0, current: 1, control: 2 };
        questionsAtPoints.sort((a, b) => priority[a.basis] - priority[b.basis]);
        // One grid moving together can otherwise bury every other missed target.
        // Within a shift, keep focus first. Prefer a possible wrong choice
        // (especially a sibling) over empty space. Only a replay can tell.
        const labelOrControl = ['label', ...controlRoles.map(([, selector]) => selector)].join(',');
        const rank = q => {
          if (q.basis === 'focus') return 3;
          const { element, oldHit } = moves.get(q);
          if (!oldHit) return 0;
          // A disabled button in a clickable row can absorb the press.
          // Stop at the first control even when it is outside the sample.
          const nearest = closest(oldHit, labelOrControl);
          const other = controlOf(nearest);
          if (!controls.has(other) || contains(other, element)) return 0;
          return other.parentElement === element.parentElement ? 2 : 1;
        };
        const shifts = new Map();
        const distinct = [];
        for (const q of questionsAtPoints) {
          if (q.kind !== 'moved-target') { distinct.push(q); continue; }
          const key = [q.wasDisabled, q.nowHits, ...q.nowPx.map((value, i) => Math.round(value - q.pointPx[i]))].join(',');
          const index = shifts.get(key);
          if (index === undefined) {
            shifts.set(key, distinct.length);
            distinct.push(q);
          } else {
            const first = distinct[index];
            if (rank(q) > rank(first)) distinct[index] = q;
            distinct[index].count = first.count + 1;
          }
        }
        review.unshift(...distinct.slice(0, 4));
        omitted += Math.max(0, distinct.length - 4);
      }
      if (Object.keys(signals).length) {
        const question = Object.keys(questions).filter((key) => signals[key]).map((key) => questions[key]).join(' ');
        review.unshift({ kind: 'task', question, signals });
      }
      return { viewport, review, edges, scrollports, omitted };
    };
    if (!pendingClip) return { boxes, view: finish() };
    const { ready, result } = observeClip(pendingClip);
    return { boxes, ready, complete: received => finish(result(received)) };
  };
  if (options.targets) return { context: provenance, ...await page.evaluate(inspect, options) };
  // Keep the original receivers in the browser until any checks on their
  // geometry have finished. Only the plain report leaves the page.
  const before = action && await page.evaluateHandle(inspect, { ...options, capture: true });
  let snapshot;
  try {
    if (action) await action(page);
    snapshot = await page.evaluateHandle(inspect, { ...options, before });
    const data = await surfaceReading(snapshot);
    return await completeSurface(page, { context: provenance, ...data }, options.scope,
      options.probeMasks ? snapshot : undefined);
  } finally {
    try { await snapshot?.dispose(); }
    finally { await before?.dispose(); }
  }
}

async function surfaceReading(snapshot) {
  const view = await snapshot.evaluate(state => state.view);
  if (view) return view;
  // Bound only the pending observation. The application's own clock may
  // be paused. Completion also releases the observer and any pending read.
  let timer;
  try {
    const received = await Promise.race([
      snapshot.evaluate(state => state.ready),
      new Promise(resolve => { timer = setTimeout(() => resolve(false), 250); }),
    ]);
    return await snapshot.evaluate((state, ok) => state.complete(ok), received);
  } finally { clearTimeout(timer); }
}

/** Pure. Same-role groups should share a first-line text edge; offsets declare intended indentation:
 * `target`'s first line starts at least `min` px right of `from`'s. A target without visible
 * text is a `missing` finding, never a silent pass.
 */
export function compareEdges(measurement, { groups, offsets = [], tolerance: limit = 1 } = {}) {
  const targets = measuredTargets(measurement);
  tolerance(limit);
  if (!Array.isArray(groups) || !groups.length) throw new TypeError('groups must be a non-empty array');
  for (const group of groups) {
    if (!Array.isArray(group) || group.length < 2 || new Set(group).size !== group.length) {
      throw new TypeError('each group must list at least two distinct target names');
    }
    group.forEach((name) => measured(targets, name, 'group'));
  }
  if (!Array.isArray(offsets)) throw new TypeError('offsets must be an array');
  for (const offset of offsets) {
    measured(targets, offset?.target, 'offset.target');
    measured(targets, offset?.from, 'offset.from');
    if (!Number.isFinite(offset.min)) throw new TypeError('offset.min must be a number');
  }
  const findings = [];
  const missing = new Set();
  const present = (name) => {
    if (targets[name].firstLine) return true;
    if (!missing.has(name)) {
      missing.add(name);
      findings.push({ kind: 'missing', targets: [name], values: [null], detail: `${name} has no visible text` });
    }
    return false;
  };
  for (const group of groups) {
    const names = group.filter(present);
    if (names.length < 2) continue;
    const values = names.map((name) => targets[name].firstLine.x);
    const low = values.indexOf(Math.min(...values)), high = values.indexOf(Math.max(...values));
    const spread = values[high] - values[low];
    if (spread > limit) {
      findings.push({ kind: 'edge', targets: names, values,
        detail: `first-line x differs by ${px(spread)}: ${names[low]} at ${px(values[low])}, ${names[high]} at ${px(values[high])}; tolerance ${px(limit)}` });
    }
  }
  for (const { target, from, min } of offsets) {
    if (![target, from].map(present).every(Boolean)) continue;
    const values = [targets[target].firstLine.x, targets[from].firstLine.x];
    const indent = values[0] - values[1];
    if (indent < min - limit) {
      findings.push({ kind: 'offset', targets: [target, from], values,
        detail: `${target} starts ${px(indent)} right of ${from}; declared at least ${px(min)}, tolerance ${px(limit)}` });
    }
  }
  return { pass: findings.length === 0, findings };
}

/** Pure. The vertical center of `control`'s box against the center of `text`'s first line. */
export function compareRow(measurement, { control, text, tolerance: limit = 2 } = {}) {
  const targets = measuredTargets(measurement);
  const box = measured(targets, control, 'control').rect;
  const line = measured(targets, text, 'text').firstLine;
  tolerance(limit);
  if (!(box.width > 0 && box.height > 0)) return { pass: false, delta: null, detail: `${control} has no rendered box` };
  if (!line) return { pass: false, delta: null, detail: `${text} has no visible text` };
  const delta = box.y + box.height / 2 - line.centerY;
  return { pass: Math.abs(delta) <= limit, delta,
    detail: `${control} center is ${px(Math.abs(delta))} ${delta > 0 ? 'below' : 'above'} the first line of ${text}; tolerance ${px(limit)}` };
}

/** Computed indicator styles of one element as it is now. Does not focus or blur: the caller
 * performs the real pointer or keyboard action between snapshots.
 */
export async function indicatorStyle(page, { context, target } = {}) {
  const provenance = evidenceContext(context);
  selector(target, 'target');
  const observed = await page.evaluate(({ target, properties }) => {
    const matches = Document.prototype.querySelectorAll.call(document, target);
    if (matches.length !== 1) throw new Error(`Expected one target: ${target}; got ${matches.length}`);
    const element = matches[0];
    const style = getComputedStyle(element);
    return { active: Reflect.get(Document.prototype, 'activeElement', document) === element,
      focusVisible: element.matches(':focus-visible'),
      style: Object.fromEntries(properties.map((name) => [name, style[name]])) };
  }, { target, properties: INDICATOR_PROPERTIES });
  return { context: provenance, selector: target, ...observed };
}

/** Pure. Visual properties that differ between two snapshots of the same target; the active and
 * focus-visible flags are ignored. An outline with style none or zero width and the color of a
 * zero-width border side are not visible, so their other values do not count as a change.
 */
export function indicatorDiff(before, after) {
  for (const [label, snapshot] of [['before', before], ['after', after]]) {
    if (!snapshot?.style || INDICATOR_PROPERTIES.some((name) => typeof snapshot.style[name] !== 'string')) {
      throw new TypeError(`${label} must come from indicatorStyle`);
    }
  }
  if (before.selector !== after.selector) throw new TypeError('snapshots must describe the same target');
  const visible = (style) => {
    const shown = { ...style };
    if (style.outlineStyle === 'none' || parseFloat(style.outlineWidth) === 0) {
      for (const name of ['outlineStyle', 'outlineWidth', 'outlineColor', 'outlineOffset']) shown[name] = 'none';
    }
    for (const side of ['Top', 'Right', 'Bottom', 'Left']) {
      if (parseFloat(style[`border${side}Width`]) === 0) shown[`border${side}Color`] = 'none';
    }
    return shown;
  };
  const a = visible(before.style), b = visible(after.style);
  return INDICATOR_PROPERTIES.filter((name) => a[name] !== b[name])
    .map((property) => ({ property, before: before.style[property], after: after.style[property] }));
}
