import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { readInlineMarks } from '../../assets/playwright/inline-marks.mjs';

let browser;
before(async () => {
  browser = await chromium.launch({
    ...(process.env.UI_TEST_CHROMIUM ? { executablePath: process.env.UI_TEST_CHROMIUM } : {}),
  });
});
after(async () => { await browser?.close(); });

const style = `<style>
  body { margin: 0; font: 20px Arial, sans-serif }
  .row { display: flex; align-items: center; gap: 6px; min-height: 28px }
  .mark { width: 20px; height: 20px; flex: none }
  .low { transform: translateY(6px) }
  .hidden-copy { position: absolute; width: 1px; height: 1px; overflow: hidden;
    white-space: nowrap; clip-path: inset(50%); pointer-events: none }
</style>`;
const sprite = `<svg style="display:none" aria-hidden="true"><defs>
  <symbol id="stamp" viewBox="0 0 20 20"><rect x="5" y="11" width="10" height="8"/></symbol>
</defs></svg>`;
const mark = (extra = '') => `<svg class="mark ${extra}" viewBox="0 0 20 20" aria-hidden="true"><use href="#stamp"/></svg>`;
const row = (extra = '') => `<div class="row">${mark(extra)}<span>Private example words</span></div>`;

const identities = (page, review) => page.evaluate((rows) => rows.map(({ mark, label }) => ({
  group: document.querySelector(mark)?.parentElement.id,
  label: label ? document.querySelector(label)?.id : undefined,
})), review);

test('preserves the shift from a visible SVG instance and distinguishes its displaced artwork', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`${style}${sprite}${row()}${row('low')}`);
    const report = await readInlineMarks(page);
    assert.equal(report.review.length, 2);
    assert.equal(report.omitted, 0);
    const [fault, control] = report.review;
    for (const centre of ['cap', 'x']) {
      assert.equal(Number((fault.boxOffsetPx[centre] - control.boxOffsetPx[centre]).toFixed(2)), 6);
      assert.equal(Number((control.artworkOffsetPx[centre] - control.boxOffsetPx[centre]).toFixed(2)), 5);
    }
    assert.ok(control.boxOffsetPx.cap > control.boxOffsetPx.x);
    assert.doesNotMatch(JSON.stringify(report), /Private example words|pass|fail/);
  } finally { await page.close(); }
});

test('pointer-transparent rows outside the clipping ancestor become visible only after scrolling', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`${style}${sprite}<style>body{height:100vh}
      section{height:28px;overflow:hidden} .row{pointer-events:none}</style>
      <section>${row()}${row('low')}</section>`);
    const read = async () => (await readInlineMarks(page)).review;
    const initial = await read();
    assert.equal(initial.length, 1);
    await page.locator('section').evaluate((box) => { box.scrollTop = 28; });
    const after = await read();
    assert.equal(after.length, 1);
    assert.notEqual(after[0].mark, initial[0].mark);
    assert.equal(Number((after[0].boxOffsetPx.cap - initial[0].boxOffsetPx.cap).toFixed(2)), 6);
  } finally { await page.close(); }
});

test('reports the scaled separation at the visible size inside a translated preview', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`${style}${sprite}<div id="preview" style="transform:translate(50px, 30px) scale(.5);
      transform-origin:top left">${row()}${row('low')}</div>`);
    const { review } = await readInlineMarks(page, { scope: '#preview' });
    assert.equal(review.length, 2);
    const [fault, control] = review;
    for (const centre of ['cap', 'x']) {
      assert.equal(Number((fault.boxOffsetPx[centre] - control.boxOffsetPx[centre]).toFixed(2)), 3);
      assert.equal(Number((control.artworkOffsetPx[centre] - control.boxOffsetPx[centre]).toFixed(2)), 2.5);
    }
  } finally { await page.close(); }
});

test('uses visible local text in an open dialog and preserves focus, selection, DOM and scroll', async () => {
  const page = await browser.newPage({ viewport: { width: 600, height: 360 } });
  try {
    await page.setContent(`${style}${sprite}${row()}<dialog><div class="row" id="inside">${mark()}
      <span class="hidden-copy">Do not select this clipped duplicate</span><span id="label">Visible example</span>
    </div><button>Close</button></dialog><div style="height:200vh"></div>`);
    await page.evaluate(() => {
      document.querySelector('dialog').showModal();
      window.scrollTo(0, 40);
      const selection = document.createRange();
      selection.selectNodeContents(document.querySelector('#label'));
      getSelection().addRange(selection);
      window.records = [];
      new MutationObserver((changes) => window.records.push(...changes)).observe(document.body, {
        attributes: true, childList: true, subtree: true, characterData: true,
      });
    });
    const before = await page.evaluate(() => [scrollY, document.activeElement.tagName, getSelection().toString()]);
    const report = await readInlineMarks(page, { scope: 'dialog' });
    assert.deepEqual(await identities(page, report.review), [{ group: 'inside', label: 'label' }]);
    assert.deepEqual((await readInlineMarks(page)).review, report.review);
    assert.deepEqual(await page.evaluate(() => [scrollY, document.activeElement.tagName, getSelection().toString()]), before);
    assert.equal(await page.evaluate(() => window.records.length), 0);
  } finally { await page.close(); }
});

test('reports uncertain visibility below a transparent hit target and excludes an opaque cover', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`${style}${sprite}<style>
      section { position:relative; width:350px }
      .target { position:absolute; inset:0; border:0; background:transparent }
      .opaque { background:#333 }
    </style><section id="transparent">${row('low')}<button class="target" aria-label="Open"></button></section>
    <section id="opaque">${row('low')}<button class="target opaque" aria-label="Open"></button></section>`);
    assert.equal(await page.evaluate(() => document.elementFromPoint(10, 15).className), 'target');
    const { review } = await readInlineMarks(page);
    assert.equal(review.length, 1);
    assert.deepEqual(review[0].atPx, [0, 10]);
    assert.ok(review[0].boxOffsetPx);
    assert.match(review[0].gaps.join(), /transparent hit target/i);
    assert.deepEqual((await readInlineMarks(page, { scope: '#opaque' })).review, []);
  } finally { await page.close(); }
});

test('handles a labeled control whose generated hit area extends beyond its own box', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`${style}${sprite}<style>
      section { position:relative; width:350px }
      button { background:transparent; border:0 }
      button::after { content:""; position:absolute; inset:0 }
      .opaque button::after { background:#333 }
    </style><section id="transparent">${row('low')}<button><strong>Open details</strong></button></section>
    <section class="opaque" id="opaque">${row('low')}<button><strong>Open details</strong></button></section>`);
    assert.equal(await page.evaluate(() => document.elementFromPoint(10, 15).tagName), 'BUTTON');
    const { review } = await readInlineMarks(page);
    assert.equal(review.length, 1);
    assert.ok(review[0].boxOffsetPx);
    assert.match(review[0].gaps.join(), /transparent hit target/i);
    assert.deepEqual((await readInlineMarks(page, { scope: '#opaque' })).review, []);
  } finally { await page.close(); }
});

test('gives gaps for ambiguous, wrapped, transformed and image evidence, and ignores a chart', async () => {
  const page = await browser.newPage();
  try {
    const image = `data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><rect width="20" height="20"/></svg>')}`;
    await page.setContent(`${style}${sprite}
      <div class="row" id="ambiguous"><span>Same</span>${mark()}<span>Same</span></div>
      <div class="row" id="wrapped">${mark()}<span style="width:75px">Words that wrap</span></div>
      <div class="row" id="skew">${mark()}<span style="transform:skewY(5deg)">Skewed label</span></div>
      <div class="row" id="image"><img class="mark" src="${image}" alt=""><span>Image label</span></div>
      <div class="row" id="chart"><svg width="40" height="25"><rect width="40" height="25"/>
        <text x="5" y="12">1</text></svg><span>Chart legend</span></div>
      <div class="row"><button id="unrelated" aria-label="Dismiss" style="padding:0">${mark()}</button>
        <span>Text next to a separate button</span></div>
      <div class="row" id="offscreen" style="position:absolute;top:-100px">${mark()}<span>Old copy</span></div>`);
    const { review } = await readInlineMarks(page);
    const groups = await identities(page, review);
    const evidence = Object.fromEntries(groups.map(({ group }, index) => [group, review[index]]));
    assert.deepEqual(Object.keys(evidence).sort(), ['ambiguous', 'image', 'skew', 'wrapped']);
    assert.match(evidence.ambiguous.gaps.join(), /multiple neighboring labels/i);
    assert.match(evidence.wrapped.gaps.join(), /multiple lines/i);
    assert.match(evidence.skew.gaps.join(), /text geometry/i);
    assert.ok(evidence.image.boxOffsetPx);
    assert.equal(evidence.image.artworkOffsetPx, undefined);
    assert.match(evidence.image.gaps.join(), /artwork centre unavailable/i);
  } finally { await page.close(); }
});

test('retains the larger visible discrepancy when repeated rows exceed the report budget', async () => {
  const page = await browser.newPage({ viewport: { width: 500, height: 1200 } });
  try {
    await page.setContent(`${style}${sprite}${row().repeat(39)}${row('low')}`);
    const { review, omitted } = await readInlineMarks(page);
    assert.equal(review.length + omitted, 40);
    assert.ok(omitted > 0);
    const strongest = await page.locator(review[0].mark).getAttribute('class');
    assert.match(strongest, /low/);
    assert.equal(new Set(review.map(({ mark }) => mark)).size, review.length);
  } finally { await page.close(); }
});
