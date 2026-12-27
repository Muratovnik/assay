/** Review nearby rendered labels and small graphics in the current viewport. */
export async function readInlineMarks(page, { scope = 'body' } = {}) {
  return page.evaluate((selector) => {
    const doc = Document.prototype;
    const matches = doc.querySelectorAll.call(document, selector);
    if (matches.length !== 1) throw new Error(`Expected one target: ${selector}; got ${matches.length}`);
    const root = matches[0];

    const graphics = 'svg:not(svg *), img:not(svg *)';
    const controls = 'button, a[href], [role="button"], [role="link"]';
    const context = doc.createElement.call(document, 'canvas').getContext('2d');
    const range = doc.createRange.call(document);
    const labelCache = new WeakMap();
    const groupCache = new WeakMap();
    const middle = (rect) => (rect.top + rect.bottom) / 2;
    const rounded = (value) => Number(value.toFixed(2));

    function transparentHitTarget(element, x, y) {
      if (!element.matches(controls)) return false;
      const clear = (style) => style.backgroundColor === 'rgba(0, 0, 0, 0)'
        && style.backgroundImage === 'none' && style.boxShadow === 'none';
      if (!clear(getComputedStyle(element))) return false;
      const pseudo = ['::before', '::after'].map((part) => getComputedStyle(element, part))
        .filter((style) => style.content !== 'none' && style.content !== 'normal' && style.display !== 'none'
          && style.visibility === 'visible');
      if (pseudo.some((style) => style.content !== '""' || !clear(style)
          || ['Top', 'Right', 'Bottom', 'Left'].some((side) => parseFloat(style[`border${side}Width`]) > 0))) return false;
      if (!element.childElementCount && !element.textContent.trim()) return true;
      const box = element.getBoundingClientRect();
      const outside = x < box.left || x >= box.right || y < box.top || y >= box.bottom;
      return outside && pseudo.some((style) => style.position === 'absolute' || style.position === 'fixed');
    }

    function visibilityAt(element, rect) {
      let left = Math.max(0, rect.left), right = Math.min(innerWidth, rect.right);
      let top = Math.max(0, rect.top), bottom = Math.min(innerHeight, rect.bottom);
      if (right <= left || bottom <= top) return null;
      if (getComputedStyle(element).visibility !== 'visible') return null;
      let box = element;
      while (box && getComputedStyle(box).display === 'contents') box = box.parentElement;
      if (!box?.checkVisibility({ opacityProperty: true, contentVisibilityAuto: true })) return null;
      const ignoresPointer = getComputedStyle(box).pointerEvents === 'none';
      if (ignoresPointer) {
        // Hit testing skips pointer-transparent boxes, including visually hidden labels.
        for (let ancestor = box; ancestor; ancestor = ancestor.parentElement) {
          const style = getComputedStyle(ancestor);
          if (style.clip !== 'auto' || style.clipPath !== 'none') return null;
          const boxed = style.display !== 'inline' && style.display !== 'contents';
          if (!boxed || (style.overflowX === 'visible' && style.overflowY === 'visible')) continue;
          // A hit on a common ancestor does not imply a pointer-transparent
          // child survived clipping. Intersect the actual sampling area.
          const bounds = ancestor.getBoundingClientRect();
          if (style.overflowX !== 'visible') {
            if (ancestor.clientWidth <= 2) return null;
            const sx = ancestor.offsetWidth ? bounds.width / ancestor.offsetWidth : 1;
            const x = bounds.left + ancestor.clientLeft * sx;
            left = Math.max(left, x);
            right = Math.min(right, x + ancestor.clientWidth * sx);
          }
          if (style.overflowY !== 'visible') {
            if (ancestor.clientHeight <= 2) return null;
            const sy = ancestor.offsetHeight ? bounds.height / ancestor.offsetHeight : 1;
            const y = bounds.top + ancestor.clientTop * sy;
            top = Math.max(top, y);
            bottom = Math.min(bottom, y + ancestor.clientHeight * sy);
          }
          if (right <= left || bottom <= top) return null;
        }
      }
      // Hit-test small samples to exclude covered or clipped copies without changing scroll.
      const belongs = (hit) => box.contains(hit) || (ignoresPointer && hit.contains(box));
      let behindHitTarget = false;
      for (const fraction of [0.25, 0.5, 0.75]) {
        const x = left + (right - left) * fraction, y = (top + bottom) / 2;
        const hit = doc.elementFromPoint.call(document, x, y);
        if (hit && belongs(hit)) return 'direct';
        if (!hit || !transparentHitTarget(hit, x, y)) continue;
        for (const candidate of doc.elementsFromPoint.call(document, x, y)) {
          if (belongs(candidate)) {
            behindHitTarget = true;
            break;
          }
          if (!transparentHitTarget(candidate, x, y)) break;
        }
      }
      return behindHitTarget ? 'behind-hit-target' : null;
    }

    function textScale(element) {
      let scale = 1;
      for (let ancestor = element; ancestor; ancestor = ancestor.parentElement) {
        const style = getComputedStyle(ancestor);
        if (style.rotate !== 'none' || style.perspective !== 'none') return null;
        if (style.transform !== 'none') {
          const matrix = new DOMMatrixReadOnly(style.transform);
          if (matrix.m12 || matrix.m21 || matrix.m23 || matrix.m32 || matrix.m24 || matrix.m34
              || matrix.m14 || matrix.m44 !== 1 || matrix.m22 <= 0) return null;
          scale *= matrix.m22;
        }
        if (style.scale !== 'none') {
          const [x, y = x] = style.scale.split(' ').map(Number);
          scale *= y;
        }
        scale *= parseFloat(style.zoom) || 1;
      }
      return scale > 0 ? scale : null;
    }

    function letterCentres(element, rect, style) {
      if (!context || style.writingMode !== 'horizontal-tb') return null;
      const scale = textScale(element);
      if (!scale) return null;
      context.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
      context.fontStretch = style.fontStretch;
      context.fontVariantCaps = style.fontVariantCaps;
      const capitals = context.measureText('H');
      const lowercase = context.measureText('x');
      const baseline = rect.top + capitals.fontBoundingBoxAscent * scale;
      if (!Number.isFinite(baseline) || !capitals.actualBoundingBoxAscent || !lowercase.actualBoundingBoxAscent) {
        return null;
      }
      const centre = (metrics) => baseline + (metrics.actualBoundingBoxDescent - metrics.actualBoundingBoxAscent) * scale / 2;
      return { cap: centre(capitals), x: centre(lowercase) };
    }

    function readLabel(node) {
      if (labelCache.has(node)) return labelCache.get(node);
      const element = node.parentElement;
      let label = null;
      if (element && /[\p{L}\p{N}]/u.test(node.data)
          && !element.closest('svg, img, canvas, select, script, style, textarea, [role="img"]')) {
        range.setStart(node, node.data.search(/\S/));
        range.setEnd(node, node.data.trimEnd().length);
        const rects = [...range.getClientRects()].filter((rect) => rect.width > 0 && rect.height > 0);
        const visible = rects.map((rect) => ({ rect, visibility: visibilityAt(element, rect) }))
          .filter(({ visibility }) => visibility);
        if (visible.length) {
          const style = getComputedStyle(element);
          const first = visible[0].rect;
          const singleLine = rects.every((rect) => Math.abs(rect.top - first.top) < 0.5);
          const centres = singleLine ? letterCentres(element, first, style) : null;
          const gap = singleLine ? 'Letter centre unavailable for this text geometry or font.'
            : 'Nearby label occupies multiple lines.';
          label = { element, rects: visible, centres, gap };
        }
      }
      labelCache.set(node, label);
      return label;
    }

    function labelsIn(group) {
      if (groupCache.has(group)) return groupCache.get(group);
      const walker = doc.createTreeWalker.call(document, group, NodeFilter.SHOW_TEXT);
      const labels = [];
      let visited = 0;
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (++visited > 96) {
          groupCache.set(group, null);
          return null;
        }
        const label = readLabel(node);
        if (label) labels.push(label);
      }
      groupCache.set(group, labels);
      return labels;
    }

    function nearbyLabel(mark, box) {
      const control = mark.closest(controls);
      for (let group = mark.parentElement, depth = 0;
        group && root.contains(group) && depth < 5; group = group.parentElement, depth++) {
        const labels = labelsIn(group);
        if (!labels) break;
        const nearby = [];
        for (const label of labels) {
          if (control && label.element.closest(controls) !== control) continue;
          const size = Math.max(...label.rects.map(({ rect }) => rect.height));
          if (Math.max(box.width, box.height) > size * 2.5) continue;
          let best;
          for (const { rect, visibility } of label.rects) {
            const horizontal = Math.max(rect.left - box.right, box.left - rect.right);
            const vertical = Math.abs(middle(box) - middle(rect));
            if (horizontal < -2 || horizontal > size * 1.5 || vertical > Math.max(size, box.height)) continue;
            const score = Math.max(horizontal, 0) + vertical / 2;
            if (!best || score < best.score) best = { ...label, rect, visibility, score };
          }
          if (best) nearby.push(best);
        }
        nearby.sort((a, b) => a.score - b.score);
        const [best, next] = nearby;
        if (next && next.score - best.score <= 2) return { gap: 'Multiple neighboring labels have similar geometry.' };
        if (best) return best;
        if (group === control) break;
      }
      return null;
    }

    function artworkMiddle(mark) {
      if (!(mark instanceof SVGSVGElement)) return null;
      const shape = mark.getBBox();
      const matrix = mark.getScreenCTM();
      if (!matrix || !(shape.width || shape.height)) return null;
      return new DOMPoint(shape.x + shape.width / 2, shape.y + shape.height / 2).matrixTransform(matrix).y;
    }

    function pathTo(element) {
      const path = [];
      for (let node = element; node; node = node.parentElement) {
        const index = [...(node.parentElement?.children ?? [])].indexOf(node) + 1;
        path.unshift(`${CSS.escape(node.localName)}${index ? `:nth-child(${index})` : ''}`);
      }
      return path.join(' > ');
    }

    const seen = new Set();
    const observations = [];
    for (const mark of root.querySelectorAll(graphics)) {
      if (mark instanceof SVGSVGElement && (mark.querySelector('text:not(defs *), foreignObject')
          || !mark.querySelector('path, use, rect, circle, ellipse, line, polyline, polygon, image'))) continue;
      if (mark instanceof HTMLImageElement && !mark.naturalWidth) continue;
      const box = mark.getBoundingClientRect();
      const visibility = visibilityAt(mark, box);
      if (!visibility) continue;
      const label = nearbyLabel(mark, box);
      if (!label) continue;
      const key = [box.left, box.top, box.width, box.height, label.rect?.left, label.rect?.top]
        .map((value) => Math.round(value ?? -1)).join(',');
      if (seen.has(key)) continue;
      seen.add(key);
      const row = { kind: 'inline-mark', question: 'Does this mark sit where intended beside the neighboring letters?',
        mark: pathTo(mark), atPx: [rounded(box.left), rounded(box.top)],
        ...(label.element && { label: pathTo(label.element) }) };
      const gaps = [];
      if (visibility === 'behind-hit-target' || label.visibility === 'behind-hit-target') {
        gaps.push('A transparent hit target overlaps this pair. Confirm the mark and label are visible on screen.');
      }
      if (!label.centres) {
        observations.push({ strength: -1, row: { ...row, gaps: [...gaps, label.gap] } });
        continue;
      }
      const offset = (centre) => ({ cap: rounded(centre - label.centres.cap), x: rounded(centre - label.centres.x) });
      const artwork = artworkMiddle(mark);
      const boxOffsetPx = offset(middle(box));
      const evidence = { ...row, boxOffsetPx, estimate: 'CSS px below H and x centres derived from the text Range and font metrics.' };
      if (Number.isFinite(artwork)) {
        evidence.artworkOffsetPx = offset(artwork);
        evidence.artwork = 'SVG geometry estimate. Paint such as stroke, filters and clipping may change visible bounds.';
      } else gaps.push('Artwork centre unavailable. Only the element box was measured.');
      if (gaps.length) evidence.gaps = gaps;
      const offsets = evidence.artworkOffsetPx ?? boxOffsetPx;
      observations.push({ strength: Math.min(Math.abs(offsets.cap), Math.abs(offsets.x)), row: evidence });
    }
    observations.sort((a, b) => b.strength - a.strength);
    const limit = 32;
    return { review: observations.slice(0, limit).map(({ row }) => row), omitted: Math.max(0, observations.length - limit) };
  }, scope);
}
