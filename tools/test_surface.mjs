import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import { chromium } from 'playwright';
import { comparePaths, reviewLine, reviewTask } from '../skills/ui-delivery/assets/playwright/journey.mjs';
import { readSurface, reviewSurface } from '../skills/ui-delivery/assets/playwright/layout.mjs';
import { sweepStates } from '../skills/ui-delivery/assets/playwright/matrix.mjs';

let browser, page;
before(async () => {
  browser = await chromium.launch();
  page = await browser.newPage({ viewport: { width: 390, height: 720 } });
});
after(async () => browser?.close());
const context = { build: 'fixture', scenario: 'initial', state: 'default', data: 'local' };
const read = async html => {
  await page.setContent(html);
  const view = await readSurface(page, { context });
  assert.doesNotMatch(JSON.stringify(view.review), /secret/i);
  return view.review.filter(item =>
    ['competing-controls', 'repeated-feedback', 'similar-groups', 'repeated-readings'].includes(item.kind));
};

test('capture the original choice before showing candidates, even when both exits work', async () => {
  const load = () => page.setContent(`<main>Draft <button onclick="this.parentNode.remove()">×</button>
    <input value="private-draft"><aside>File <button onclick="this.parentNode.remove()">×</button></aside></main>`);
  const calls = [];
  const inspect = async (choice, stop, question) => {
    await load();
    return reviewTask(page, {
      context, mode: 'phone-390',
      first: (...args) => {
        assert.deepEqual(args, [page]);
        calls.push('choose');
        return { choice, cue: 'near file', predicted: 'draft', concerns: question ? [{ question }] : [] };
      },
      exercise: async (page, picked) => {
        calls.push('exercise');
        if (stop) throw new Error('private-error');
        const leave = async name => {
          await page.getByRole('button').nth(name === 'outer' ? 0 : 1).click();
          return await page.locator('input').isVisible() &&
            await page.locator('input').inputValue() === 'private-draft' ? 'draft' : 'gone';
        };
        const observed = await leave(picked);
        await load();
        return { observed, comparison: await leave(picked === 'outer' ? 'inner' : 'outer') };
      },
      answer(q, evidence) {
        calls.push(q.kind);
        if (q.kind === 'competing-controls' && evidence) {
          return { decision: 'explained', cue: 'panel heading', predicted: 'draft', ...evidence };
        }
      },
    });
  };
  const label = { ...context, mode: 'phone-390' };
  const status = (report, override) => JSON.parse(reviewLine({ ...label, ...override }, report)
    .slice('ASSAY_UI_REVIEW '.length)).status;
  const open = await inspect('inner', false, 'Can I tell which level stays open?');
  assert.deepEqual(calls, ['choose', 'exercise', 'competing-controls', 'first-reading']);
  assert.equal(open.initial.choice, 'inner');
  assert.equal(open.inconclusive[0].kind, 'first-reading');
  assert.equal(status(open), 'unresolved');
  const good = await inspect('inner');
  assert.equal(status(good), 'checked');
  for (const key of Object.keys(label)) assert.equal(status(good, { [key]: 'other' }), 'unresolved');
  assert.equal(status(undefined), 'unresolved');
  assert.throws(() => reviewLine({ ...label, mode: 'line\nbreak' }, good), /mode/);
  const wrong = await inspect('outer');
  assert.equal(status(wrong), 'defect');
  assert.ok(wrong.findings.some(q => q.kind === 'task'));
  const gap = await inspect('inner', true, 'What is saved?');
  assert.equal(status(gap), 'unresolved');
  assert.deepEqual(gap.initial.concerns, ['What is saved?']);
  assert.doesNotMatch(JSON.stringify(gap) + reviewLine(label, open), /private-|which level/);
});

test('only the view order changes, the saved record and the feedback must follow the selection', async () => {
  const expected = { selected: 'saved', neighbor: 'open', feedback: 'north' };
  const flow = (wrong, silent) => comparePaths(page, { context, expected,
    setup: async p => {
      await p.setContent(`<button id="sort" onclick="list.prepend(list.lastElementChild)">Sort</button>
        <ol id="list"><li id="north" aria-selected="true">open</li><li id="south">open</li></ol>
        <button id="save">Save</button><output></output>
        <script>
          document.querySelector('#save').onclick = () => {
            const row = document.querySelector('${wrong ? 'li' : '[aria-selected]'}');
            row.textContent = 'saved';
            if (!${silent}) document.querySelector('output').textContent = row.id;
          };
        </script>`);
      return p.locator('[aria-selected]').getAttribute('id');
    },
    condition: p => p.locator('li').first().getAttribute('id'),
    vary: p => p.getByText('Sort').click(),
    act: p => p.getByText('Save').click(),
    observe: async p => ({
      selected: await p.locator('#north').innerText(),
      neighbor: await p.locator('#south').innerText(),
      feedback: await p.locator('output').innerText() || 'none',
    }),
  });
  const clean = await flow(false, false);
  assert.deepEqual(clean.visited, ['baseline', 'variant']);
  assert.ok(clean.pass);
  const moved = await flow(true, false);
  assert.deepEqual(moved.inconclusive, []);
  assert.deepEqual(moved.findings.map(f => [f.path, f.field]),
    [['variant', 'selected'], ['variant', 'neighbor'], ['variant', 'feedback']]);
  const silent = await flow(false, true);
  assert.deepEqual(silent.findings.map(f => f.field), ['feedback', 'feedback']);
});

test('look across containers and ignore names that cannot distinguish visible artwork', async () => {
  const icon = (name, path) => `<button aria-label="secret-${name}"><svg width="20" height="20">
    <title>${name}</title><path d="${path}" stroke="black"/></svg></button>`;
  const cross = 'M0 0 L20 20 M20 0 L0 20';
  const body = second => `<header>${icon('exit', cross)}</header><main>${icon('remove', second)}</main>`;
  const [pair] = await read(body(cross));
  assert.equal(pair.kind, 'competing-controls');
  assert.equal(pair.basis, 'artwork');
  assert.equal(pair.atPx.length, 2);
  assert.deepEqual(await read(body('M0 10 H20')), []);
});

test('compare visible words across roles and clipped alternatives with distinct full names', async () => {
  const [pair] = await read('<a href="/secret-route">Reserve</a> <button>Reserve</button>');
  assert.equal(pair.basis, 'label');
  const options = width => `<style>button { width:${width}px; white-space:nowrap; overflow:hidden;
    text-overflow:ellipsis }</style><button>Secret flight east</button><button>Secret flight west</button>`;
  const [cut] = await read(options(62));
  assert.equal(cut.basis, 'clipped');
  assert.deepEqual(await read(options(160)), []);
});

test('a repeated outcome and two similar switchers both deserve a closer look', async () => {
  const message = '<output>Secret change saved</output>';
  const group = (role, a, b) => `<div role="${role}"><button>${a}</button><button>${b}</button></div>`;
  const result = await read(`${group('tablist', 'Map', 'Routes')}${group('toolbar', 'Day', 'Week')}
    <div>${message}</div><div>${message}</div>`);
  assert.deepEqual(result.map(r => r.kind).sort(), ['repeated-feedback', 'similar-groups']);
});

test('ignore hidden, inactive, remote and repeated per-row controls', async () => {
  const row = name => `<li>${name}<button>Change</button></li>`;
  assert.deepEqual(await read(`<ul>${row('A')}${row('B')}</ul><button>Buy</button>
    <button disabled>Buy</button><button hidden>Buy</button><button style="opacity:0">Buy</button>
    <button style="position:absolute;top:500px">Buy</button><button inert>Buy</button>`), []);
  const [unlabeled] = await read(`<ul>${row('')}${row('')}</ul>`);
  assert.equal(unlabeled.basis, 'label');
});

test('bound repeated questions and account for the remainder', async () => {
  await page.setContent('<button>+</button>'.repeat(100));
  const view = await readSurface(page, { context });
  assert.equal(view.review.filter(item => item.kind === 'competing-controls').length, 8);
  assert.ok(view.omitted > 0);
});

test('compare across the full view and use visible native captions, including external labels', async () => {
  const [apart] = await read(`<header><button>Start <span>over</span></button></header>
    <footer style="margin-top:400px"><button>Start over</button></footer>`);
  assert.equal(apart.basis, 'label');
  const radio = label => `<label><input type=radio name=slot>12:00</label>
    <input id=later type=radio name=slot><label for=later>${label}</label>`;
  const [same] = await read(radio('12:00'));
  assert.equal(same.basis, 'label');
  assert.deepEqual(await read(radio('13:00')), []);
});

test('a same-color suffix does not distinguish choices even across a wide gap', async () => {
  const pair = color => `<fieldset style="background:white;color:black">
    <label><input type=radio name=id>Exit <span>A</span></label>
    <label style="margin-left:125px"><input type=radio name=id>Exit <span>B</span></label>
    </fieldset><style>span {color:${color}}</style>`;
  assert.equal((await read(pair('white')))[0].basis, 'label');
  assert.deepEqual(await read(pair('black')), []);
});

test('sample a same-column reading once per table without exporting values', async () => {
  const column = units => '<table>' + units.map((u, i) =>
    `<tr><th>Sensor ${i}</th><td>874321${u}</td></tr>`).join('') + '</table>';
  const readings = await read(column(['', '', '']));
  assert.deepEqual(readings.map(item => item.kind), ['repeated-readings']);
  assert.doesNotMatch(JSON.stringify(readings), /874321/);
  assert.deepEqual(await read(column(['kg', 'm'])), []);
  assert.deepEqual(await read('<table><tr><td>12</td><td>12</td></tr></table>'), []);
  const row = '<tr><td>12</td><td>34</td></tr>';
  assert.equal((await read(`<table>${row}${row}</table>`)).length, 1);
  assert.deepEqual(await read(`<table>${row}<tr style="opacity:0"><td>12</td></tr></table>`), []);
});

test('a working button cannot establish which scope a reader would close', async () => {
  const load = panes => page.setContent(`<main>
    <header>Set <button onclick="document.querySelector('main').remove()">×</button></header>
    <section>First <button onclick="this.closest('${panes === 1 ? 'main' : 'section'}').remove()">×</button></section>
    ${panes === 2 ? '<section>Second</section>' : ''}
  </main>`);
  for (const panes of [1, 2]) {
    await load(panes);
    const view = await readSurface(page, { context });
    const pair = view.review.find(q => q.kind === 'competing-controls');
    assert.ok(pair);
    const results = [];
    for (const index of [0, 1]) {
      await load(panes);
      await page.locator('button').nth(index).click();
      results.push(await page.locator('section').count());
    }
    assert.deepEqual(results, [0, panes - 1]);
    const report = reviewSurface(view, q => q === pair ? { decision: 'ambiguous', results } : undefined);
    assert.ok(report.inconclusive.some(item => item.reply?.results === results));
    assert.equal(report.pass, false);
  }
});

test('a visible form owner explains matching actions, a result on the wrong object fails', async () => {
  const form = name => `<form><b>${name}</b>
    <button type="button" onclick="this.closest('form').querySelector('output').textContent='Ready'">End</button>
    <output>Running</output></form>`;
  const html = form('North') + form('South');
  for (const wrong of [false, true]) {
    const result = await sweepStates(page, { context,
      load: () => page.setContent(wrong ? html.replace("this.closest('form')", "document.forms[1]") : html),
      measure: async (page, context) => {
        const view = await readSurface(page, { context });
        const predicted = 'Ready/Running';
        await page.locator('button').first().click();
        const observed = (await page.locator('output').allTextContents()).join('/');
        await page.setContent(html);
        await page.locator('button').last().click();
        const comparison = (await page.locator('output').allTextContents()).join('/');
        assert.equal(comparison, 'Running/Ready');
        return reviewSurface(view, q => {
          if (['task', 'competing-controls', 'repeated-feedback'].includes(q.kind)) {
            return { decision: 'explained', cue: 'Name beside each action and status', predicted, observed, comparison };
          }
        });
      } });
    assert.deepEqual(result.unmeasured, []);
    assert.deepEqual(result.inconclusive, []);
    assert.equal(result.pass, !wrong);
    const entries = wrong ? result.findings : result.results.default.explained;
    assert.deepEqual(entries.map(q => q.kind).sort(), ['competing-controls', 'repeated-feedback', 'task']);
  }
});
