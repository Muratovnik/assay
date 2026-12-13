import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { measureText, readSurface, compareEdges, compareRow, indicatorStyle, indicatorDiff } from '../../assets/playwright/layout.mjs';

const html = await readFile(new URL('./layout-fixture.html', import.meta.url), 'utf8');
const context = { build: 'synthetic-layout', scenario: 'layout', state: 'rendered', data: 'fixed-settings' };
let browser;
before(async () => {
  browser = await chromium.launch({
    ...(process.env.UI_TEST_CHROMIUM ? { executablePath: process.env.UI_TEST_CHROMIUM } : {}),
  });
});
after(async () => { await browser?.close(); });

test('the first view pairs label insets with frames and keeps paint on a scroll box distinct from child paint', async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 650 } });
  try {
    await page.setContent(`<style>body { margin: 0 } section { width: 300px; height: 90px; overflow: auto }
      div { width: 500px; height: 120px } .fade { mask-image: linear-gradient(black, transparent) }</style>
      <h1 style="margin-left:15px">Private title</h1>
      <main>
        <h2 style="opacity:0">Hidden heading</h2>
        <a aria-current="page" style="display:block;margin-left:10px;padding-left:5px">Private item</a>
        <section class="fade"><div></div></section><section><div class="fade"></div></section>
      </main>`);
    const report = await readSurface(page, { context });
    assert.deepEqual(report.edges.map(({ left, textLeft }) => [left, textLeft]), [[15, 15], [10, 15]]);
    assert.equal(report.scrollports.length, 2);
    assert.match(report.scrollports[0].maskOnScrollBox, /gradient/);
    assert.equal(report.scrollports[1].maskOnScrollBox, undefined);
    assert.deepEqual(report.scrollports[0].content, [500, 120]);
    assert.ok(!JSON.stringify(report).includes('Private'));
    assert.ok(!Object.hasOwn(report, 'pass'));
    const scoped = await readSurface(page, { context, scope: 'main' });
    assert.equal(scoped.edges.length, 1);
    await assert.rejects(readSurface(page, { context, scope: 'section' }), /Expected one target/);
  } finally { await page.close(); }
});

test('an empty feedback host is not evidence that the action was acknowledged', async () => {
  const page = await browser.newPage({ viewport: { width: 400, height: 300 } });
  try {
    await page.setContent(`<style>[role=status] {min-height: 32px}</style>
      <button onclick="document.querySelector('[role=status]').innerHTML='<b>Private reply</b>'">Send</button>
      <div role="status"><span hidden>Private prior reply</span></div>
      <div role="status" hidden>Private result</div>`);
    const status = async () => (await readSurface(page, { context })).review.find(q => q.kind === 'task');
    const before = await status();
    assert.equal(before.signals.feedback.count, 1);
    assert.equal(before.signals.feedback.withText, 0);
    assert.match(before.question, /accepted/i);
    await page.getByRole('button').click();
    const after = await status();
    assert.equal(after.signals.feedback.withText, 1);
    assert.doesNotMatch(JSON.stringify([before, after]), /Private/);
  } finally { await page.close(); }
});

test('one task question follows what is on screen before and after a choice', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`<style>main { width: 430px } input { display:block }</style>
      <a href="/Private">Private link</a>
      <main>
        <input value="Private input">
        <input type="checkbox" checked>
        <button onclick="this.hidden = true; document.querySelector('output').hidden = false">Save</button>
        <output hidden>Private result</output>
        <button style="opacity:0">Hidden action</button>
        <div style="position:absolute;top:2000px"><button>Later</button></div>
      </main>`);
    const read = async () => (await readSurface(page, { context, scope: 'main' })).review;
    const [before] = await read();
    assert.equal(before.kind, 'task');
    assert.deepEqual(Object.keys(before.signals).sort(), ['actions', 'choices', 'fields']);
    assert.equal(before.signals.actions.count, 1);
    assert.match(before.question, /scope/i);
    assert.match(before.question, /input/i);
    assert.match(before.question, /reopen/i);
    assert.equal(await page.evaluate(() => document.activeElement.tagName), 'BODY');
    assert.equal(await page.evaluate(() => scrollY), 0);
    await page.locator('button:has-text("Save")').click();
    const [after] = await read();
    assert.deepEqual(Object.keys(after.signals).sort(), ['choices', 'feedback', 'fields']);
    assert.match(after.question, /result/i);
    const full = await readSurface(page, { context, probeMasks: true });
    assert.equal(full.review[0].signals.links.count, 1);
    assert.match(full.review[0].question, /return/i);
    assert.doesNotMatch(JSON.stringify([before, after, full]), /Private/);
  } finally { await page.close(); }
});

test('the first reading distinguishes clipped labels from scrollable or fitting neighbors', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`<style>
      .short { width: 4ch; white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
      .full { width: 40ch }
    </style>
    <main>
      <div class="short"><span>Private East</span></div>
      <div class="short" dir="rtl">تفاصيل المكتب</div>
      <div class="short full">Private West</div>
      <div class="short" style="overflow:auto;text-overflow:clip">Private South</div>
      <div class="short" id="next" style="font:16px monospace">Open<img width="180" alt=""></div>
      <div class="short" id="room" style="font:16px monospace">OK<img width="180" alt=""></div>
      <div class="short" hidden>Private North</div>
    </main>`);
    const read = async () => (await readSurface(page, { context })).review.find(q => q.kind === 'task');
    const task = await read();
    assert.equal(task.signals.cutText.count, 3);
    assert.equal(task.signals.cutText.atPx.length, 3);
    const { targets } = await measureText(page, { context, targets: { next: '#next', room: '#room' } });
    assert.equal(targets.next.clipped.ellipsis, true, 'the ellipsis for the image takes a letter');
    assert.equal(targets.room.clipped.ellipsis, false, 'these letters still fit beside the ellipsis');
    assert.match(task.question, /apart/i);
    assert.doesNotMatch(JSON.stringify(task), /Private|تفاصيل/);
    await page.addStyleTag({ content: '.short { width: 40ch }' });
    assert.equal(await read(), undefined);
  } finally { await page.close(); }
});

test('a fraction of a pixel can trigger an ellipsis even at equal integer widths', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`<style>
      div { font: 16px monospace; width: max-content; white-space: nowrap; overflow: hidden;
            text-overflow: ellipsis; padding: 0 3px; border: 1px solid }
    </style>
    <div id="short">Overnight</div><div id="fit">Overnight</div>`);
    const sizes = await page.locator('#short').evaluate((box) => {
      const natural = parseFloat(getComputedStyle(box).width);
      box.style.width = (natural - 0.0625) + 'px';
      return [box.clientWidth, box.scrollWidth];
    });
    assert.equal(sizes[0], sizes[1], 'both widths round to the same CSS pixel');
    const ink = await page.locator('#short').screenshot();
    const { targets } = await measureText(page, { context, targets: { short: '#short', fit: '#fit' } });
    assert.equal(targets.short.clipped.ellipsis, true);
    assert.equal(targets.fit.clipped.ellipsis, false);
    const { review } = await readSurface(page, { context });
    assert.equal(review.find(q => q.kind === 'task').signals.cutText.count, 1);
    await page.addStyleTag({ content: '#short { text-overflow: clip }' });
    assert.ok(!ink.equals(await page.locator('#short').screenshot()), 'a real ellipsis changes the paint');
  } finally { await page.close(); }
});

test('fitting labels keep their ink with fractional padding, indents, scaling and RTL', async () => {
  const page = await browser.newPage({ viewport: { width: 400, height: 250 } });
  try {
    await page.setContent(`<style>div { font: 16px monospace; white-space: nowrap; overflow: hidden;
      text-overflow: ellipsis; width: 260px; padding: 0 12.1px }</style>
      <div id="fraction">Overnight</div>
      <div id="end" dir="rtl">Overnight</div>
      <div id="scale" style="transform:scale(.8);padding:0 12px">Overnight</div>
      <div id="indent" style="text-indent:-3px">Overnight</div>`);
    const before = await page.screenshot();
    const { targets } = await measureText(page, { context, targets: {
      fraction: '#fraction', end: '#end', scale: '#scale', indent: '#indent',
    } });
    const { review } = await readSurface(page, { context });
    await page.addStyleTag({ content: 'div {overflow:visible}' });
    assert.ok(before.equals(await page.screenshot()), 'all four paint the same without clipping');
    for (const [name, value] of Object.entries(targets)) assert.equal(value.clipped.overflow, false, name);
    assert.deepEqual(review, []);
  } finally { await page.close(); }
});

test('visible amounts in an action or feedback keep both clues, concealed amounts add none', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`<style>.short { font:16px monospace; width:7ch; white-space:nowrap;
      overflow:hidden; text-overflow:ellipsis }</style>
      <main><button>91%</button><output>€10</output><meter value=".5">50%</meter></main>
      <aside><div class="short">Public name 12345%</div><div class="short">Public name $1000</div>
        <div class="short">Public name <span>99%</span></div>
        <div style="position:absolute;white-space:pre">Public name${'\n'.repeat(60)}100%</div></aside>
      <section><input value="75%"><textarea>65%</textarea><div contenteditable>55%</div></section>`);
    const cues = async (scope) => (await readSurface(page, { context, scope })).review[0].signals;
    const amounts = await cues('main');
    assert.equal(amounts.actions.count, 1);
    assert.equal(amounts.feedback.count, 1);
    assert.equal(amounts.readings.count, 3);
    assert.deepEqual(Object.keys(await cues('aside')), ['cutText']);
    assert.deepEqual(Object.keys(await cues('section')), ['fields']);
  } finally { await page.close(); }
});

test('a concealment clip hides the control as well as a clipped wrapper', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`<style>.clipped { clip-path: inset(50%) }
      .zero { position:absolute;clip:rect(0,0,0,0) }</style>
      <button class="clipped">One</button><button class="zero">Two</button>
      <div class="clipped"><button>Three</button></div><button>Four</button>`);
    const task = (await readSurface(page, { context })).review.find(q => q.kind === 'task');
    assert.equal(task.signals.actions.count, 1);
  } finally { await page.close(); }
});

test('readings are leads without the data, with bounded locations and no invented task', async () => {
  const page = await browser.newPage();
  try {
    await page.setContent(`<main>
      <div>٠٪</div><span>15 %</span><meter max="10" value="7">seven</meter>
      <progress></progress><div>￥９８７</div>
      <span hidden>87%</span><textarea hidden>83%</textarea>
      <div style="height:16px;overflow:hidden"><div style="margin-top:100px">82%</div></div>
    </main>
    <section>Signed 2026</section>`);
    const { review } = await readSurface(page, { context });
    const task = review.find(q => q.kind === 'task');
    assert.deepEqual(Object.keys(task.signals), ['readings']);
    assert.equal(task.signals.readings.count, 5);
    assert.equal(task.signals.readings.atPx.length, 3);
    assert.match(task.question, /units/i);
    assert.doesNotMatch(JSON.stringify(task), /seven|15 %|９８７/);
    assert.deepEqual((await readSurface(page, { context, scope: 'section' })).review, []);
  } finally { await page.close(); }
});

test('the first-view inventory uses on-screen lines at every heading level', async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 650 } });
  try {
    await page.setContent(`<style>body, h2, h4, h5, h6 { margin: 0; font: 16px/40px sans-serif }
      h2 { margin-top: -40px } span { padding-left: 12px } h4 { padding-left: 8px }</style>
      <h2>Above the fold<br><span>Visible</span></h2>
      <section><h4>Section</h4><h5>Group</h5><h6>Item</h6></section>`);
    const report = await readSurface(page, { context });
    assert.deepEqual(report.edges.map(({ target, textLeft }) => [target, textLeft]),
      [['h2', 12], ['h4', 8], ['h5', 0], ['h6', 0]]);
    const direct = await measureText(page, { context, targets: { heading: 'h2' } });
    assert.equal(direct.targets.heading.firstLine.x, 0, 'direct measurements include offscreen lines');
  } finally { await page.close(); }
});

test('one staggered column remains visible beside aligned columns and inset text', async () => {
  const page = await browser.newPage();
  try {
    for (const dir of ['ltr', 'rtl']) {
      await page.setContent(`<style>body, h1, h2 { margin: 0 }
        main { width: 400px } div { padding-inline-start: 9px }
        h1 { margin-inline-start: 8px } [role=toolbar] { margin-inline-start: 20px }
        section { margin-inline-start: 200px }</style>
        <main dir="${dir}"><h1>Period</h1><div role="toolbar">Month</div>
        <div aria-current="true">Details</div>
        <section><h2>Items</h2><div role="tablist">Total</div></section></main>`);
      const { review } = await readSurface(page, { context });
      assert.equal(review.length, 1);
      assert.equal(review[0].side, dir === 'rtl' ? 'right' : 'left');
      assert.equal(review[0].spread, 20);
      assert.deepEqual(review[0].offsets, dir === 'rtl' ? [0, -12, 8] : [0, 12, -8]);
      assert.deepEqual(review[0].frames, dir === 'rtl' ? [392, 380, 400] : [8, 20, 0]);
      assert.deepEqual(review[0].text, dir === 'rtl' ? [392, 371, 391] : [8, 29, 9]);
      await page.addStyleTag({ content: 'main > * { margin-inline-start: 0 !important }' });
      assert.deepEqual((await readSurface(page, { context })).review, []);
    }
  } finally { await page.close(); }
});

test('artwork edges compare inner frame bottoms within each visible family', async () => {
  const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
  try {
    const card = (tag, art) => `<${tag} class="private-frame"><h3>Private title</h3>${art}</${tag}>`;
    const drawing = card('a', '<div aria-hidden="true" class="private-art"><i></i></div>');
    const photo = card('article', '<img alt="" src="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'20\' height=\'20\'%3E%3Crect width=\'20\' height=\'20\'/%3E%3C/svg%3E">');
    await page.setContent(`<style>
      body,ul,h3 { margin:0; padding:0 } ul,main { display:flex } li { list-style:none }
      a,article { display:block; overflow:hidden; width:160px; height:120px; border:4px solid; background:coral }
      h3 { height:30px } div,img { display:block; width:100%; height:90px; background:teal }
      li:first-child a { width:230px; height:140px } article:last-child { padding-bottom:12px }
      @media(max-width:500px) { li:first-child a { height:120.5px } }
    </style><ul><li>${drawing}</li><li>${drawing}</li></ul><main>${photo}${photo}</main>`);
    const read = async (scope) => (await readSurface(page, { context, scope })).review
      .filter(q => q.kind === 'artwork-edges');
    const before = () => page.evaluate(() => [document.body.innerHTML, scrollX, scrollY]);
    const initial = await before();
    const found = await read();
    assert.deepEqual(await before(), initial);
    assert.deepEqual(found.map(q => q.bottomGapsPx), [[20, 0], [0, 12]]);
    assert.deepEqual(found[0].atPx, [[0, 0], [238, 0]]);
    assert.doesNotMatch(JSON.stringify(found), /private|data:image/i);
    await page.setViewportSize({ width: 480, height: 600 });
    assert.deepEqual(await read('ul'), []);
    await page.setViewportSize({ width: 800, height: 600 });
    for (const rule of ['li:first-child div { margin:8px; width:calc(100% - 16px) }',
      'li:first-child div { opacity:0 }', 'li:last-child a { height:140px }',
      'li:last-child div { background:none }']) {
      const style = await page.addStyleTag({ content: rule });
      assert.deepEqual(await read('ul'), [], rule);
      await style.evaluate(node => node.remove());
    }
    assert.equal((await read('ul')).length, 1);
  } finally { await page.close(); }
});

test('paired panels expose the actual seam, facing edges and a stacked control', async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 650 } });
  try {
    await page.setContent(`<style>body { margin: 0 }
      main { display: grid; grid-template-columns: repeat(2, 1fr); gap: 30px 16px }
      section { padding: 8px; height: 150px } h4 { margin: 0 }
      @media(max-width: 640px) {main { grid-template-columns: 1fr }}</style>
      <main>
        <section><h4>Private A</h4><figure></figure></section>
        <section hidden><h4>Old panel</h4></section>
        <section><h4>Private B</h4><figure></figure></section>
      </main>`);
    const pairs = async () => (await readSurface(page, { context, scope: 'main' })).review
      .filter((item) => item.kind === 'neighbors');
    const wide = await pairs();
    assert.equal(wide.length, 1);
    assert.equal(wide[0].axis, 'x');
    assert.equal(wide[0].gapPx, 16);
    assert.deepEqual(wide[0].facingBordersPx, [0, 0]);
    assert.deepEqual(wide[0].facingPaddingPx, [8, 8]);
    assert.doesNotMatch(JSON.stringify(wide), /Private|Old panel/);
    await page.addStyleTag({ content: 'main { direction: rtl; column-gap:32px } section:first-child { border-left: 2px solid }' });
    const mirrored = await pairs();
    assert.equal(mirrored[0].gapPx, 32);
    assert.deepEqual(mirrored[0].facingBordersPx, [0, 2]);
    await page.setViewportSize({ width: 560, height: 650 });
    const stacked = await pairs();
    assert.equal(stacked[0].axis, 'y');
    assert.equal(stacked[0].gapPx, 30);
    assert.deepEqual(stacked[0].facingBordersPx, [0, 0]);
    await page.addStyleTag({ content: 'main { height: 175px; overflow: hidden }' });
    assert.deepEqual(await pairs(), []);
  } finally { await page.close(); }
});

test('an allocation includes enclosing panels beyond the short table wrapper, up to the review scope', async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
  try {
    await page.setContent(`<style>body{margin:0} main{height:600px} article{height:450px}
      header{height:280px} section{height:170px} ul{height:90px; overflow:auto; margin:0}
      li{height:30px}</style>
      <main><article><header></header><section><ul>${'<li>Sample</li>'.repeat(10)}</ul></section></article></main>`);
    const rows = async (scope) => (await readSurface(page, { context, scope })).review.find((q) => q.rows);
    const entry = await rows('main');
    assert.deepEqual(entry.rows, { measured: 10, inReach: 3 });
    assert.deepEqual(entry.frameHeightsPx, [90, 170, 450, 600]);
    assert.deepEqual((await rows('article')).frameHeightsPx, [90, 170, 450]);
    await page.locator('ul').evaluate((ul) => { ul.style.height = '150px'; });
    assert.equal((await rows('article')).rows.inReach, 5);
  } finally { await page.close(); }
});

test('the first review compares repeated marks with their letters and preserves every location', async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 650 } });
  try {
    const row = `<p><svg width="16" height="16"><rect width="16" height="16"/></svg>
      <span>Private word</span></p>`;
    await page.setContent(`<style>p { display: flex; align-items: center; gap:4px; font:16px/24px Arial }
      p:last-of-type svg { transform: translateY(-4px) }</style><main>${row.repeat(3)}</main><aside>${row}</aside>`);
    const report = await readSurface(page, { context, scope: 'main' });
    const groups = report.review.find((item) => item.kind === 'inline-marks').groups;
    assert.equal(report.inlineMarks.length, 3);
    assert.equal(groups.length, 2);
    const shifted = groups.find((group) => group.atPx.length === 1);
    const regular = groups.find((group) => group.atPx.length === 2);
    assert.equal(regular.boxOffsetPx.cap - shifted.boxOffsetPx.cap, 4);
    assert.deepEqual(groups.flatMap((group) => group.atPx).sort(), report.inlineMarks.map((row) => row.atPx).sort());
    assert.doesNotMatch(JSON.stringify(report), /Private word/);
    assert.equal(report.omitted, 0);
  } finally { await page.close(); }
});

test('a nested list reports the rows in reach before scrolling, including a covering footer', async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 650 } });
  try {
    await page.setContent(`<style>main { position: relative; height: 450px }
      ol { height: 100px; overflow: auto; margin: 0 }
      li { height: 25px } footer { position:absolute; top:75px; width:100%; height:25px; background:white }</style>
      <main><ol>${'<li>Private entry</li>'.repeat(20)}<li hidden>Hidden</li></ol><footer>Summary</footer></main>`);
    const read = () => readSurface(page, { context });
    const before = await read();
    assert.equal(before.review.length, 1);
    assert.deepEqual(before.review[0].rows, { measured: 20, inReach: 3 });
    assert.equal(before.review[0].frameHeight, 100);
    assert.equal(before.review[0].contentHeight, 500);
    assert.equal(before.review[0].parentHeight, 450);
    assert.ok(!JSON.stringify(before).includes('Private'));
    await page.locator('footer').evaluate((node) => node.remove());
    assert.equal((await read()).review[0].rows.inReach, 4);
    await page.addStyleTag({ content: 'ol { height:auto }' });
    assert.deepEqual((await read()).review, []);
  } finally { await page.close(); }
});

async function withPage(scenario, variant, run) {
  const session = await browser.newContext({ viewport: { width: 900, height: 650 } });
  try {
    const page = await session.newPage();
    await page.setContent(html.replace('<script>', `<script>window.fixture = ${JSON.stringify({ scenario, variant })};`));
    page.setDefaultTimeout(5000);
    await run(page);
  } finally { await session.close(); }
}

const LIST = { heading: '#heading', theme: '#theme', units: '#units', contrast: '#contrast', more: '#more',
  digest: '#digest', digestBox: '#digest-box', quiet: '#quiet', folded: '#folded' };
const measureList = (page) => measureText(page, { context, targets: LIST });
// The fixture's policy: the section header, row labels and disclosure share one text edge;
// the contrast row is a declared sub-item, at least 16px in from its parent row.
const edgeRule = { groups: [['heading', 'theme', 'units', 'more']], offsets: [{ target: 'contrast', from: 'theme', min: 16 }] };
const edgeOracle = (measurement) => {
  const result = compareEdges(measurement, edgeRule);
  assert.ok(result.pass, result.findings.map((finding) => finding.detail).join('; '));
};
const rowOracle = (measurement) => {
  const result = compareRow(measurement, { control: 'digestBox', text: 'digest' });
  assert.ok(result.pass, result.detail);
};

test('Aligned list: shared edge, declared indent and first-line checkbox pass', () => withPage('list', 'good', async (page) => {
  const measurement = await measureList(page);
  edgeOracle(measurement);
  rowOracle(measurement);
  const { units, contrast, digest } = measurement.targets;
  assert.equal(units.lines.length, 1, 'screen-reader-only text adds no line');
  assert.ok(contrast.firstLine.x - measurement.targets.theme.firstLine.x >= 16);
  // Label and value of a row share one merged line box.
  assert.equal(contrast.lines.length, 1);
  // The label wraps, so passing compareRow shows it uses the first line, not the block center.
  assert.ok(digest.lines.length >= 2, 'the checkbox label wraps at this width');
}));

test('Fault control: a marker on one row type moves its text edge', () => withPage('list', 'marker', async (page) => {
  const measurement = await measureList(page);
  assert.throws(() => edgeOracle(measurement), { code: 'ERR_ASSERTION' });
  const [finding] = compareEdges(measurement, edgeRule).findings;
  assert.equal(finding.kind, 'edge');
  assert.ok(finding.targets.includes('units'));
  assert.ok(Math.max(...finding.values) - Math.min(...finding.values) >= 10);
}));

test('Fault control: a flattened sub-item loses its declared indentation', () => withPage('list', 'flat', async (page) => {
  const measurement = await measureList(page);
  assert.throws(() => edgeOracle(measurement), { code: 'ERR_ASSERTION' });
  assert.deepEqual(compareEdges(measurement, edgeRule).findings.map(({ kind, targets }) => ({ kind, targets })),
    [{ kind: 'offset', targets: ['contrast', 'theme'] }]);
}));

test('Fault control: a hit-area wrapper pushes the checkbox off the first line', () => withPage('list', 'hit-wrapper', async (page) => {
  const measurement = await measureList(page);
  assert.throws(() => rowOracle(measurement), { code: 'ERR_ASSERTION' });
  assert.ok(compareRow(measurement, { control: 'digestBox', text: 'digest' }).delta > 2, 'the box sits below the first line');
  edgeOracle(measurement);
}));

test('Hidden, transparent, screen-reader-only and collapsed text is missing, not a pass', () => withPage('list', 'good', async (page) => {
  const { targets } = await measureList(page);
  for (const name of ['quiet', 'folded']) {
    assert.deepEqual(targets[name].lines, [], name);
    assert.equal(targets[name].firstLine, null, name);
  }
  const result = compareEdges({ context, targets }, { groups: [['theme', 'quiet']] });
  assert.equal(result.pass, false);
  assert.deepEqual(result.findings.map(({ kind, targets }) => ({ kind, targets })), [{ kind: 'missing', targets: ['quiet'] }]);
  assert.equal(compareRow({ context, targets }, { control: 'digestBox', text: 'quiet' }).pass, false);
}));

const TEXT = { summary: '#summary' };
const fullyShown = (target) => {
  assert.equal(target.clipped.overflow, false, 'text is cut');
  assert.equal(target.clipped.ellipsis, false, 'text is truncated with an ellipsis');
  assert.equal(target.clipped.nowrap, false, 'text cannot wrap');
  assert.ok(target.lines.length >= 2, 'the summary wraps at this width');
};
test('Wrapped text inside a scrolling panel is fully shown', () => withPage('text', 'good', async (page) => {
  const measurement = await measureText(page, { context, targets: TEXT });
  fullyShown(measurement.targets.summary);
  assert.equal(await page.evaluate(() => {
    const panel = document.querySelector('#panel');
    return panel.scrollHeight > panel.clientHeight;
  }), true, 'the panel itself scrolls, so the check is about this text only');
}));

test('Fault control: nowrap with ellipsis is reported as truncated', () => withPage('text', 'ellipsis', async (page) => {
  const { targets: { summary } } = await measureText(page, { context, targets: TEXT });
  assert.throws(() => fullyShown(summary), { code: 'ERR_ASSERTION' });
  assert.deepEqual(summary.clipped, { overflow: true, ellipsis: true, nowrap: true, lineClamp: false });
  assert.equal(summary.lines.length, 1);
  await assert.rejects(measureText(page, { context, targets: TEXT, declared: 'yes' }), TypeError);
}));

const NOT_CUT = { overflow: false, ellipsis: false, nowrap: false, lineClamp: false };
for (const [variant, style] of [['styled-ellipsis', 'ellipsis'], ['styled-clamp', 'lineClamp']]) {
  test(`A declared ${style} that cuts nothing is not reported unless asked for`, () => withPage('text', variant, async (page) => {
    const { targets: { summary } } = await measureText(page, { context, targets: TEXT });
    assert.deepEqual(summary.clipped, NOT_CUT, 'a style that hides nothing is not a cut');
    fullyShown(summary);
    assert.equal(Object.hasOwn(summary, 'declared'), false);
    const { targets: { summary: asked } } = await measureText(page, { context, targets: TEXT, declared: true });
    assert.deepEqual(asked.clipped, NOT_CUT);
    assert.equal(asked.declared[style], true, `the ${style} style is in effect`);
  }));
}

test('Fault control: a line clamp that hides lines is reported as cut', () => withPage('text', 'clamp', async (page) => {
  const { targets: { summary } } = await measureText(page, { context, targets: TEXT, declared: true });
  assert.throws(() => fullyShown(summary), { code: 'ERR_ASSERTION' });
  assert.deepEqual(summary.clipped, { overflow: true, ellipsis: false, nowrap: false, lineClamp: true });
  assert.deepEqual(summary.declared, { ellipsis: false, nowrap: false, lineClamp: true });
  assert.equal(summary.lines.length, 1, 'one line stays visible');
}));

test('Fault control: a short clipping parent cuts the wrapped text', () => withPage('text', 'cut', async (page) => {
  const { targets: { summary } } = await measureText(page, { context, targets: TEXT });
  assert.throws(() => fullyShown(summary), { code: 'ERR_ASSERTION' });
  assert.deepEqual(summary.clipped, { overflow: true, ellipsis: false, nowrap: false, lineClamp: false });
}));

// Real actions only: a mouse choice of the control, then a click on preceding text (which moves
// focus to the body and sets the sequential navigation start) and a real Tab.
async function indicatorRun(page) {
  const snapshot = () => indicatorStyle(page, { context, target: '#apply' });
  const initial = await snapshot();
  await page.locator('#apply').click();
  const pointer = await snapshot();
  await page.locator('#before').click();
  await page.keyboard.press('Tab');
  const keyboard = await snapshot();
  assert.equal(pointer.active, true, 'setup: the mouse choice focused the control');
  assert.equal(keyboard.active, true, 'setup: Tab reached the control');
  return { initial, pointer, keyboard };
}
const indicatorOracle = ({ initial, pointer, keyboard }) => {
  assert.notDeepEqual(indicatorDiff(initial, keyboard), [], 'keyboard focus shows no visible indicator');
  assert.deepEqual(indicatorDiff(initial, pointer), [], 'a pointer choice shows the keyboard indicator');
};
test('Indicator written for :focus-visible appears on Tab only', () => withPage('focus', 'visible-ring', async (page) => {
  const run = await indicatorRun(page);
  indicatorOracle(run);
  assert.equal(run.pointer.focusVisible, false);
  assert.equal(run.keyboard.focusVisible, true);
  assert.deepEqual(indicatorDiff(run.initial, run.keyboard).map((change) => change.property),
    ['outlineStyle', 'outlineWidth', 'outlineColor', 'outlineOffset']);
}));
for (const variant of ['any-focus', 'no-ring']) {
  test(`Fault control: indicator ${variant} fails the indicator assertion, not setup`, () => withPage('focus', variant, async (page) => {
    const run = await indicatorRun(page);
    assert.throws(() => indicatorOracle(run), { code: 'ERR_ASSERTION' });
  }));
}

test('Helpers do not move focus or scroll and return no page text', () => withPage('focus', 'visible-ring', async (page) => {
  await page.locator('#before').click();
  await page.keyboard.press('Tab');
  const state = () => page.evaluate(() => ({ active: document.activeElement.id,
    focusVisible: document.activeElement.matches(':focus-visible'), scroll: [scrollX, scrollY] }));
  const start = await state();
  assert.deepEqual(start, { active: 'apply', focusVisible: true, scroll: [0, 0] });
  const measurement = await measureText(page, { context, targets: { before: '#before', apply: '#apply', far: '#far' } });
  const snapshot = await indicatorStyle(page, { context, target: '#before' });
  assert.deepEqual(await state(), start);
  assert.ok(measurement.targets.far.rect.y > measurement.viewport.height, 'the far target stayed below the fold');
  assert.equal(snapshot.active, false);
}));

test('Returned objects contain no text from the page', async () => {
  const outputs = [];
  const strings = new Set();
  const collect = (page) => page.evaluate(() => {
    const found = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (node.parentElement.tagName !== 'SCRIPT' && node.parentElement.tagName !== 'STYLE' && node.data.trim()) found.push(node.data.trim());
    }
    return found;
  });
  await withPage('list', 'good', async (page) => {
    (await collect(page)).forEach((text) => strings.add(text));
    outputs.push(await measureList(page));
    outputs.push(await indicatorStyle(page, { context, target: '#more' }));
  });
  await withPage('text', 'ellipsis', async (page) => {
    (await collect(page)).forEach((text) => strings.add(text));
    outputs.push(await measureText(page, { context, targets: TEXT }));
  });
  assert.ok(strings.size >= 15, 'the search covers the fixture text');
  const json = JSON.stringify(outputs);
  for (const text of strings) assert.equal(json.includes(text), false, `returned data contains "${text}"`);
});

test('Missing or ambiguous selectors throw; malformed input is a TypeError', () => withPage('list', 'good', async (page) => {
  await assert.rejects(measureText(page, { context, targets: { absent: '#missing' } }), /Expected one target/);
  await assert.rejects(measureText(page, { context, targets: { rows: '.row' } }), /Expected one target/);
  await assert.rejects(indicatorStyle(page, { context, target: 'button, #heading' }), /Expected one target/);
  await assert.rejects(measureText(page, { context: { ...context, data: '' }, targets: LIST }), TypeError);
  await assert.rejects(measureText(page, { context, targets: {} }), TypeError);
  await assert.rejects(measureText(page, { context, targets: ['#theme'] }), TypeError);
  await assert.rejects(indicatorStyle(page, { context }), TypeError);
  const measurement = await measureList(page);
  assert.throws(() => compareEdges(measurement, { groups: [['theme', 'unknown']] }), TypeError);
  assert.throws(() => compareEdges(measurement, { groups: [['theme']] }), TypeError);
  assert.throws(() => compareEdges(measurement, { groups: [['theme', 'units']], tolerance: -1 }), TypeError);
  assert.throws(() => compareEdges(measurement, { groups: [['theme', 'units']], offsets: [{ target: 'contrast', from: 'theme' }] }), TypeError);
  assert.throws(() => compareEdges({ targets: measurement.targets }, { groups: [['theme', 'units']] }), TypeError);
  assert.throws(() => compareRow(measurement, { control: 'digestBox', text: 'nothing' }), TypeError);
  const one = await indicatorStyle(page, { context, target: '#more' });
  const other = await indicatorStyle(page, { context, target: '#heading' });
  assert.throws(() => indicatorDiff(one, other), TypeError);
  assert.throws(() => indicatorDiff(one, {}), TypeError);
}));
