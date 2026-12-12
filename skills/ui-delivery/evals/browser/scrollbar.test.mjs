import { test, after, before } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { readSurface } from '../../assets/playwright/layout.mjs';

const context = { build: 'browser', scenario: 'timeline', state: 'entered', data: 'long' };
let browser;
before(async () => {
  browser = await chromium.launch({
    ignoreDefaultArgs: ['--hide-scrollbars'],
    ...(process.env.UI_TEST_CHROMIUM ? { executablePath: process.env.UI_TEST_CHROMIUM } : {}),
  });
});
after(async () => { await browser?.close(); });

async function withPanel(run) {
  const page = await browser.newPage({ viewport: { width: 850, height: 600 }, deviceScaleFactor: 2 });
  try {
    await page.setContent(`<style>
      section { margin: 24px; width: 320px; height: 130px; overflow: auto; border: 2px solid }
      .dim { mask-image: linear-gradient(to right, transparent, black 80px) }
      .dim:not(.moving) { mask-image: linear-gradient(black, black) }
      div { width: 750px; height: 60px; background: green }
      ::-webkit-scrollbar { height: 12px; width: 12px }
      ::-webkit-scrollbar-thumb { background: navy }
      </style><section class="dim"><div></div></section><section><div class="dim"></div></section>
      <script>const box = document.querySelector('section');
        box.onscroll = () => box.classList.toggle('moving', box.scrollLeft > 0 || box.scrollTop > 0)</script>`);
    await run(page, page.locator('section').first());
  } finally { await page.close(); }
}

test('mask paint changes in the scrollbar strip only after leaving the start', () => withPanel(async (page, box) => {
  const before = await readSurface(page, { context });
  assert.equal(before.review.length, 1);
  assert.equal(before.review[0].paint, 'unmeasured');
  assert.equal(await box.evaluate((el) => el.scrollLeft), 0);
  const view = await readSurface(page, { context, probeMasks: true });
  assert.equal(view.review.length, 1, 'a mask on the content alone is not a mask on the scroll box');
  assert.equal(view.review[0].paint, 'changed');
  const samples = view.review[0].samples;
  assert.equal(samples[0].changed, false);
  assert.ok(samples.some(({ offset, changed }) => offset > 0 && changed));
  assert.equal(await box.evaluate((el) => el.scrollLeft), 0);
  assert.equal(await box.getAttribute('class'), 'dim');
  assert.equal(await box.getAttribute('style'), null);
}));

test('opaque mask, vertical scrollbar and a nonzero starting offset', () => withPanel(async (page, box) => {
  await page.addStyleTag({ content: 'div { width: 100px; height: 500px } .dim.moving { mask-image: linear-gradient(black,black) }' });
  await box.evaluate((node) => { node.scrollTop = 73; });
  const view = await readSurface(page, { context, probeMasks: true });
  assert.equal(view.review[0].axis, 'y');
  assert.equal(view.review[0].paint, 'unchanged at sampled offsets');
  assert.equal(await box.evaluate((el) => el.scrollTop), 73);
}));

test('unavailable scrollbar space does not confirm stable paint', () => withPanel(async (page) => {
  await page.addStyleTag({ content: '::-webkit-scrollbar { display:none }' });
  const view = await readSurface(page, { context, probeMasks: true });
  assert.equal(view.review[0].paint, 'unmeasured');
  await assert.rejects(readSurface(page, { context, probeMasks: 'yes' }), /probeMasks/);
}));

test('an occluded strip cannot establish unchanged paint', () => withPanel(async (page) => {
  await page.addStyleTag({ content: 'body::after { content: ""; position: fixed; inset: 0; background: green }' });
  const view = await readSurface(page, { context, probeMasks: true });
  assert.equal(view.review[0].paint, 'unmeasured');
  assert.match(view.review[0].reason, /strip/);
}));

test('a newly inserted panel cannot take the next scrollbar’s measurement', () => withPanel(async (page, box) => {
  await box.evaluate((first) => {
    const second = first.nextElementSibling;
    second.className = 'dim original';
    second.firstElementChild.className = '';
    first.addEventListener('scroll', () => {
      const replacement = second.cloneNode(true);
      replacement.className = 'dim moving new';
      replacement.addEventListener('scroll', () => { replacement.dataset.probed = 'yes'; });
      second.before(replacement);
    }, { once: true });
  });
  const view = await readSurface(page, { context, probeMasks: true });
  assert.equal(view.review[0].paint, 'changed');
  assert.equal(view.review[1].paint, 'unmeasured');
  assert.equal(await page.locator('.new').getAttribute('data-probed'), null);
}));

test('a failed shot during the probe still restores the original offset', () => withPanel(async (page, box) => {
  const take = page.screenshot.bind(page);
  let shots = 0;
  page.screenshot = async (options) => {
    if (++shots === 5) throw new Error('injected capture failure');
    return take(options);
  };
  await assert.rejects(readSurface(page, { context, probeMasks: true }), /injected capture failure/);
  assert.equal(await box.evaluate((el) => el.scrollLeft), 0);
}));
