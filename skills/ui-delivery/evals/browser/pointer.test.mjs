import { test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { walkPointer } from '../../assets/playwright/pointer.mjs';
import { readSurface } from '../../assets/playwright/layout.mjs';

const context = { build: 'fixture', scenario: 'pointer trail', state: 'shown', data: 'fixed' };
const point = (x, y = 22) => ({ x, y });

async function openPage(t) {
  const executablePath = process.env.UI_TEST_CHROMIUM;
  const browser = await chromium.launch({ executablePath });
  t.after(() => browser.close());
  t.diagnostic(`Browser ${browser.version()}`);
  return browser.newPage({ viewport: { width: 120, height: 100 } });
}

async function readHint(page) {
  const hint = page.getByRole('tooltip');
  return await hint.isVisible() ? await hint.innerText() : null;
}

test('a passive inspection finds a narrow gap and a flat control before walking the real targets', async (t) => {
  const page = await openPage(t);
  await page.setContent(`<style>
    figure { position: relative; margin: 0; width: 90px; height: 40px }
    button { position: absolute; top: 10px; height: 16px; width: 20px; padding: 0; border: 0 }
  </style>
  <figure><button aria-label="Private A" style="left:0"></button>
    <button aria-label="Private B" style="left:21px"></button>
    <button aria-label="Private C" style="left:45px;height:0"></button>
    <button hidden style="left:65px"></button></figure>
  <output role="tooltip" hidden></output>
  <script>
    window.moves = 0;
    document.addEventListener('pointermove', ({target}) => {
      window.moves++;
      const tip = document.querySelector('output');
      tip.hidden = false;
      tip.textContent = target.getAttribute("aria-label") || "group";
    });
  </script>`);
  const report = await readSurface(page, { context });
  const prompts = report.review.find((item) => item.kind === 'pointer-paths');
  assert.equal(prompts.flatControls, 1);
  assert.equal(prompts.paths.length, 1);
  assert.equal(await page.evaluate(() => window.moves), 0);
  assert.doesNotMatch(JSON.stringify(report), /Private/);
  const [path] = prompts.paths;
  assert.equal(path.kind, 'gap');
  assert.ok(path.from.x < 28 && path.to.x >= 29);
  const result = await walkPointer(page, { context, ...path, surface: 'figure', read: readHint });
  assert.deepEqual(result.runs.map((r) => r.value), ['Private A', 'group', 'Private B', 'group', 'Private A']);
  await page.addStyleTag({ content: 'figure {display:none}' });
  assert.equal((await readSurface(page, { context })).review.some((q) => q.kind === 'pointer-paths'), false);
});

test('a square grid yields two real neighbors even when the sorted order also includes diagonals', async (t) => {
  const page = await openPage(t);
  await page.setContent(`<style>figure {display:grid; margin:0; width:41px; gap:1px; grid-template-columns:repeat(2,20px)}
    button {height:16px; padding:0; border:0}</style>
    <figure>${'<button></button>'.repeat(4)}</figure>
    <script>window.moves = 0; document.addEventListener('pointermove', () => window.moves++)</script>`);
  const { review } = await readSurface(page, { context });
  const gaps = review.find((q) => q.kind === 'pointer-paths')?.paths ?? [];
  assert.equal(gaps.length, 2);
  assert.ok(gaps.some(({ from, to }) => from.y === to.y && from.x < 28 && to.x >= 29));
  assert.ok(gaps.some(({ from, to }) => from.x === to.x && from.y < 24 && to.y >= 25));
  assert.equal(await page.evaluate(() => window.moves), 0);
});

test('a later one-pixel row beside a narrower gap takes priority over an easier first boundary', async (t) => {
  const page = await openPage(t);
  await page.setContent(`<style>figure {position:relative; margin:0; width:80px; height:75px}
    button {position:absolute; left:5px; width:24px; padding:0; border:0}</style>
    <figure>
      <button style="top:32.25px;height:20px"></button>
      <button style="top:29.25px;height:1px"></button>
      <button style="top:5.25px;height:20px"></button>
    </figure>`);
  const report = await readSurface(page, { context });
  const { paths } = report.review.find((item) => item.kind === 'pointer-paths');
  assert.equal(paths.length, 1);
  assert.equal(paths[0].from.y, 38);
  assert.ok(paths[0].to.y >= 41);
});

test('the path across an edge samples both halves of a dot and stays on the requested figure', async (t) => {
  const page = await openPage(t);
  await page.setContent(`<style>
    figure {position:relative; margin:0; width:95px; height:50px}
    .field {position:absolute; left:10px; top:5px; width:74px; height:32px}
    i {position:absolute; background:green; border-radius:50%; left:-4px; bottom:-4px; width:8px; height:8px}
    [role=img] {position:absolute; inset:0}
  </style>
  <figure id="chart"><div class="field"><i></i><span role="img" tabindex="0" aria-label="low"></span></div></figure>
  <figure id="other"></figure>`);
  const read = async (scope) => (await readSurface(page, { context, scope })).review.find((q) => q.kind === 'pointer-paths');
  assert.equal(await read('#other'), undefined);
  const edge = (await read('#chart')).paths.find((p) => p.kind === 'edge' && p.from.y !== p.to.y);
  assert.ok(edge.from.y >= 41 && edge.from.y < 45 && edge.to.y >= 45 && edge.to.y < 49);
  assert.ok(edge.from.x >= 18 && edge.from.x < 22 && edge.from.x === edge.to.x);
  const result = await walkPointer(page, { context, ...edge, surface: '#chart',
    read: (p, { x, y }) => p.evaluate(([x, y]) =>
      document.elementFromPoint(x, y)?.matches('[role=img]') ? 'low' : null, [x, y]) });
  assert.deepEqual(result.runs.map((r) => r.value), ['low', null, 'low']);
  // Both 45.25 and 45.5 sit between the same two whole CSS pixels.
  await page.addStyleTag({ content: '.field {top:5.25px} i {bottom:-0.25px}' });
  const narrow = await read('#chart');
  assert.ok(!narrow?.paths.some((p) => p.kind === 'edge' && p.from.y !== p.to.y));
});

async function loadTrack(page, continuous) {
  await page.setContent(`
    <style>
      #track { position: absolute; left: 20px; top: 20px; width: 5px; height: 6px; background: green }
    </style>
    <div id="track"></div>
    <output role="tooltip" hidden></output>
    <script>
      {
        const hint = document.querySelector('output');
        document.querySelector('#track').addEventListener('pointermove', ({ clientX }) => {
          requestAnimationFrame(() => {
            hint.hidden = false;
            hint.textContent = ${continuous} || clientX === 22 ? 'day' : clientX < 22 ? 'A' : 'B';
          });
        });
      }
    </script>`);
}

test('endpoint moves miss a one-pixel hint change on a single receiving mark', async (t) => {
  const page = await openPage(t);
  const options = { context, from: point(20), to: point(24), surface: '#track', read: readHint };
  await loadTrack(page, false);

  const endpoints = [];
  for (const x of [20, 24, 20]) {
    await page.mouse.move(x, 22);
    await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    endpoints.push(await readHint(page));
  }
  assert.deepEqual(endpoints, ['A', 'B', 'A']);

  const fault = await walkPointer(page, options);
  assert.equal(fault.samples, 9);
  assert.deepEqual(fault.runs, [
    { direction: 'out', from: point(20), to: point(21), samples: 2, value: 'A' },
    { direction: 'out', from: point(22), to: point(22), samples: 1, value: 'day' },
    { direction: 'both', from: point(23), to: point(23), samples: 3, value: 'B' },
    { direction: 'back', from: point(22), to: point(22), samples: 1, value: 'day' },
    { direction: 'back', from: point(21), to: point(20), samples: 2, value: 'A' },
  ]);
  assert.deepEqual(fault.context, context);

  await loadTrack(page, true);
  const stable = await walkPointer(page, options);
  assert.deepEqual(stable.runs, [
    { direction: 'both', from: point(20), to: point(20), samples: 9, value: 'day' },
  ]);
});

test('a 0% hint hit, an on-screen absence and an offscreen point are distinct', async (t) => {
  const page = await openPage(t);
  await page.setContent(`
    <style>
      #edge { position: absolute; left: 0; top: 20px; width: 1px; height: 8px; background: green }
    </style>
    <div id="edge"></div>
    <output role="tooltip" hidden>0%</output>
    <script>
      const hint = document.querySelector('output');
      document.querySelector('#edge').onpointermove = (event) => hint.hidden = event.clientY >= 24;
    </script>`);
  let reads = 0;
  const sample = async (position, overrides = {}) => {
    const report = await walkPointer(page, {
      context, from: position, to: position, surface: '#edge',
      read: async (target) => {
        reads++;
        return readHint(target);
      },
      ...overrides,
    });
    assert.equal(report.runs.length, 1);
    return report.runs[0];
  };

  assert.equal((await sample(point(0))).value, '0%');
  const absent = await sample(point(0, 25));
  assert.equal(absent.value, null);
  assert.equal(absent.unmeasured, undefined);
  const offscreen = await sample(point(-1));
  assert.equal(await page.evaluate(() => document.elementFromPoint(-1, 22)), null);
  assert.equal(offscreen.unmeasured, 'outside-viewport');
  assert.equal(Object.hasOwn(offscreen, 'value'), false);
  assert.equal((await sample(point(1))).unmeasured, 'missing-surface');
  assert.equal((await sample(point(0), { ready: () => false })).unmeasured, 'not-ready');
  assert.equal((await sample(point(0), { read: () => ' ' })).unmeasured, 'unreadable');

  const fractional = point(0.2, 22.3);
  assert.equal((await sample(fractional)).value, '0%');
  assert.equal((await sample(fractional)).value, '0%');
  t.mock.method(page.mouse, 'move', () => page.locator('#edge').dispatchEvent('pointermove', {
    clientX: fractional.x, clientY: fractional.y, pointerType: 'mouse', isPrimary: true,
  }));
  assert.equal((await sample(fractional)).unmeasured, 'unconfirmed-pointermove');
  assert.equal(reads, 4);
});

test('a disappearing sibling cannot make an intercepted move look measured', async (t) => {
  const page = await openPage(t);
  await page.setContent(`
    <style>
      #plot { position: absolute; inset: 20px auto auto 20px; width: 5px; height: 6px; background: green }
      #seam { position: absolute; inset: 20px auto auto 22px; width: 1px; height: 6px; background: gray }
    </style>
    <div id="plot" data-moves="0" onpointermove="this.dataset.moves++"></div>
    <div id="seam" onpointermove="this.remove()"></div>
    <output role="tooltip">A</output>`);
  const sample = point(22);
  const report = await walkPointer(page, { context, from: sample, to: sample, surface: '#plot', read: readHint });
  assert.equal(await page.locator('#plot').getAttribute('data-moves'), '0');
  assert.equal(await page.locator('#seam').count(), 0);
  assert.equal(await page.evaluate(() => document.elementFromPoint(22, 22).id), 'plot');
  assert.deepEqual(report.runs, [
    { direction: 'out', from: sample, to: sample, samples: 1, unmeasured: 'different-receiver' },
  ]);
});

test('invalid coordinates and overlong walks are rejected before moving', async () => {
  const inputs = { context, from: point(0), read: readHint };
  await assert.rejects(walkPointer(null, { ...inputs, to: point(NaN) }), /finite CSS pixel coordinates/);
  await assert.rejects(walkPointer(null, { ...inputs, to: point(201) }), /limited to 401 samples/);
});
