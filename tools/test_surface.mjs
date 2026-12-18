import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import { chromium } from 'playwright';
import { comparePaths, matchReview, reviewLine, reviewTask } from '../skills/ui-delivery/assets/playwright/journey.mjs';
import { indicatorStyle, readSurface, readSurfaceAfter, reviewSurface } from '../skills/ui-delivery/assets/playwright/layout.mjs';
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
  for (const key of Object.keys(label)) {
    assert.equal(status(good, { [key]: 'other' }), 'unresolved');
    assert.deepEqual(matchReview({ ...label, [key]: 'other' }, good).gaps, [key]);
  }
  assert.deepEqual(matchReview(label).gaps, ['report']);
  assert.equal(status({ ...good, explained: {} }), 'unresolved');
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

test('a recipient reconciles each first-reading answer before accepting a handoff', async () => {
  await page.setContent('<main>Draft</main>');
  const expected = { ...context, mode: 'phone' };
  const reply = { decision: 'explained', cue: 'badge', predicted: 'saved', observed: 'saved',
    comparison: 'The other record did not change' };
  const report = await reviewTask(page, {
    mode: expected.mode, context,
    first: () => ({ choice: 'save', cue: 'badge', predicted: 'saved',
      concerns: [{ question: 'Which draft?' }, { question: 'Which folder?' }] }),
    exercise: () => reply, answer: () => reply,
  });
  const source = { ...expected, initial: structuredClone(report.initial) };
  assert.equal(Object.hasOwn(source.initial, 'surface'), false);
  const [one, two] = report.explained.filter(q => q.kind === 'first-reading');
  const rest = report.explained.filter(q => q.kind !== 'first-reading');
  const send = (...rows) => ({ ...report, explained: [...rest, ...rows] });
  const check = (returned, gaps) => {
    const result = matchReview(source, returned);
    assert.equal(result.status, gaps.length ? 'unresolved' : 'checked');
    assert.deepEqual(result.gaps.sort(), gaps.sort());
    const line = reviewLine(source, returned);
    assert.equal(JSON.parse(line.slice('ASSAY_UI_REVIEW '.length)).status, result.status);
    assert.doesNotMatch(line, /Which|folder|draft/);
  };
  check(send(one), ['missing:1']);
  check(send(two, one, structuredClone(one)), []);
  const legacy = [one, two].map(({ concernIndex, ...row }) => row);
  check(send(...legacy), []);
  check(send(one, legacy[1]), ['address', 'missing:1']);
  check(send(one, { ...two, concernIndex: 2 }), ['missing:1', 'unknown:2']);
  check(send(one, { ...two, question: 'Changed?' }), ['changed:1']);
  check(send(one, { ...two, concernIndex: [0, 1] }), ['address', 'missing:1']);
  check(send(one, one), ['missing:1']);
  check(send(one, two, { ...two, reply: { ...reply, cue: 'different' } }), ['conflict:1']);
  check(send(one, { ...two, reply: {} }), ['evidence:1']);
  check(send(one, { ...two, reply: { ...reply, observed: 'lost' } }), ['evidence:1']);
  check({ ...send(one), initial: { ...report.initial, concerns: ['Which draft?'] } }, ['initial', 'missing:1']);
  check({ ...report, explained: [...rest, null] }, ['report']);
  check({ ...report, initial: null }, ['reading']);
  check({ ...report, initial: null, findings: [null], inconclusive: [null] }, ['report']);
  check({ ...report, initial: { ...report.initial, concerns: ['Which draft?', 'Edited?'] },
    explained: [...rest, one, { ...two, question: 'Edited?' }] }, ['initial', 'changed:1']);
  check(send(one, { ...two, question: 'Which draft?' }), ['changed:1']);
  assert.equal(matchReview({ ...source, initial: undefined }, report).status, 'unresolved');
  assert.equal(matchReview(expected, send(one)).status, 'unresolved');
});

test('a successful task does not erase a surface question lost in transit', async () => {
  await page.setContent('<main><button>×</button><button>×</button></main>');
  const expected = { ...context, mode: 'narrow' };
  const reply = { decision: 'explained', cue: 'panel', predicted: 'closed',
    observed: 'closed', comparison: 'second exit closes the same panel' };
  const report = await reviewTask(page, {
    context, mode: expected.mode,
    first: () => ({ choice: 'first', cue: reply.cue, predicted: reply.predicted }),
    exercise: () => reply,
  });
  const source = { ...expected, initial: structuredClone(report.initial) };
  const key = 'competing-controls';
  const open = report.inconclusive.find(row => row.kind === key);
  assert.ok(open);
  const passed = { ...report, pass: true, inconclusive: [] };
  const clean = { ...passed, explained: [...report.explained, ...report.inconclusive.map(q => ({ ...q, reply }))] };
  const status = sent => matchReview(source, JSON.parse(JSON.stringify(sent))).status;
  assert.equal(status(report), 'unresolved');
  assert.equal(status(clean), 'checked');
  const sent = (...rows) => ({ ...clean, explained: rows });
  const answer = clean.explained.find(row => row.kind === key);
  const rest = clean.explained.filter(row => row !== answer);
  assert.equal(status(sent(...rest)), 'unresolved');
  assert.equal(status(sent(...rest, { ...answer, atPx: [] })), 'unresolved');
  assert.equal(status(sent(answer, ...rest, structuredClone(answer))), 'checked');
  assert.equal(status(sent(...clean.explained, { ...answer, reply: { ...reply, cue: 'other' } })), 'unresolved');
  assert.equal(status({ ...clean, initial: { ...clean.initial, surface: undefined } }), 'unresolved');
  assert.doesNotMatch(reviewLine(source, clean), /surface|panel|controls/);
});

test('a measured scroll region can be explained and cannot be dropped', async () => {
  await page.setContent('<div style="overflow:auto;height:45px"><ul>' +
    '<li>Open</li>'.repeat(10) + '</ul></div>');
  const expected = { ...context, mode: 'scroll' };
  const reply = { decision: 'explained', cue: 'track', predicted: 'more',
    observed: 'more', comparison: 'short list fits' };
  const report = await reviewTask(page, {
    context, mode: expected.mode,
    first: () => ({ choice: 'scroll', cue: reply.cue, predicted: reply.predicted }),
    exercise: () => reply, answer: () => reply,
  });
  const row = report.explained.find(q => q.rows?.measured === 10);
  assert.ok(row);
  assert.equal(matchReview(expected, report).status, 'checked');
  const removed = { ...report, explained: report.explained.filter(q => q !== row) };
  assert.equal(matchReview(expected, removed).status, 'unresolved');
  const { surface, ...legacy } = report.initial;
  assert.equal(matchReview({ ...expected, initial: legacy }, report).status, 'checked');
  assert.equal(matchReview(expected, { ...report, initial: legacy }).status, 'checked');
});

test('equal measurements in separate panes keep separate answers', async () => {
  const pane = text => '<div style="overflow:auto;height:45px"><ul>' +
    ('<li>' + text + '</li>').repeat(10) + '</ul></div>';
  await page.setContent(pane('Open') + pane('Done'));
  const expected = { ...context, mode: 'two' };
  const reply = { decision: 'explained', cue: 'track', predicted: 'more',
    observed: 'more', comparison: 'short list fits' };
  let ordinal = 0;
  const report = await reviewTask(page, {
    context, mode: expected.mode,
    first: () => ({ choice: 'scroll', cue: reply.cue, predicted: reply.predicted }),
    exercise: () => reply,
    answer: q => q.rows ? { ...reply, cue: ++ordinal === 1 ? 'open' : 'done' } : reply,
  });
  const rows = report.explained.filter(q => q.rows);
  assert.equal(rows.length, 2);
  assert.equal(matchReview(expected, report).status, 'checked');
  const exchanged = report.explained.map(row => row === rows[1] ? structuredClone(rows[0]) : row);
  assert.equal(matchReview(expected, { ...report, explained: exchanged }).status, 'unresolved');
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

test('a redundant exit can return focus correctly and still leave a choice unexplained', async () => {
  const load = () => page.setContent(`<button id="open" onclick="panel.showModal()">Files</button>
    <input value="draft"><dialog id="panel"><h2>File</h2>
    <button onclick="panel.close()">×</button><button onclick="panel.close()">×</button></dialog>`);
  const start = () => page.locator('#open').click();
  await load();
  await start();
  const attempts = [];
  const report = await reviewTask(page, {
    context, mode: 'keyboard',
    first: () => ({ choice: 'first', cue: 'by title', predicted: 'draft' }),
    exercise: async p => {
      for (const index of [0, 1]) {
        if (index) { await load(); await start(); }
        await p.locator('dialog button').nth(index).press('Enter');
        attempts.push(await p.evaluate(() => document.activeElement.id === 'open' &&
          !document.querySelector('dialog').open && document.querySelector('input').value));
      }
      return { observed: attempts[0], comparison: attempts[1] };
    },
  });
  assert.deepEqual(attempts, ['draft', 'draft']);
  assert.equal(report.pass, false);
  assert.ok(report.inconclusive.some(q => q.kind === 'competing-controls'));
});

const targetChanges = view => view.review.filter(q => ['moved-target', 'clipped-target'].includes(q.kind));

test('a follow-up locates the old point where the same next control now misses', async () => {
  await page.setContent(`<style>body{margin:0}button{display:block;width:120px;height:40px}</style>
    <button id="mode" onclick="this.nextElementSibling.style.transform='translateY(50px)'">Expand</button>
    <button onclick="this.textContent='done'">Secret</button>`);
  let calls = 0;
  const view = await readSurfaceAfter(page, { context }, async p => {
    calls++;
    await p.locator('#mode').click();
  });
  assert.equal(calls, 1);
  assert.doesNotMatch(JSON.stringify(view), /secret/i);
  const hits = targetChanges(view);
  assert.deepEqual(hits.map(q => [q.kind, q.pointPx, q.nowPx]), [['moved-target', [60, 60], [60, 110]]]);
  assert.equal(await page.evaluate(() => document.activeElement.id), 'mode');
  const next = page.locator('button').last();
  await page.mouse.click(...hits[0].pointPx);
  assert.equal(await next.innerText(), 'Secret');
  await page.mouse.click(...hits[0].nowPx);
  assert.equal(await next.innerText(), 'done');
});

test('a visible command can miss its old center precisely when it becomes available', async () => {
  for (const disabled of ['disabled', 'aria-disabled="true"']) {
    await page.setContent(`<style>body{margin:0}button,input{box-sizing:border-box;display:block;width:120px;height:40px}</style>
      <input oninput="const b=this.nextElementSibling; b.disabled=false; b.removeAttribute('aria-disabled');
        b.style.marginLeft='150px'">
      <button ${disabled} onclick="this.textContent='done'">Secret</button>
      <button disabled>Unavailable</button>`);
    const view = await readSurfaceAfter(page, { context }, p => p.locator('input').fill('3'));
    const lost = targetChanges(view);
    assert.deepEqual(lost.map(q => [q.kind, q.pointPx, q.nowPx, q.wasDisabled]),
      [['moved-target', [60, 60], [210, 60], true]]);
    assert.doesNotMatch(JSON.stringify(lost), /secret/i);
    const next = page.locator('button').first();
    await page.mouse.click(...lost[0].pointPx);
    assert.equal(await next.innerText(), 'Secret');
    await page.mouse.click(...lost[0].nowPx);
    assert.equal(await next.innerText(), 'done');
  }
});

test('enabling in reach and moving a command that remains disabled need no warning', async () => {
  await page.setContent(`<style>button{width:120px;height:40px;display:block}</style>
    <button disabled>Save</button><button disabled>Delete</button><button aria-hidden="true">Hidden</button>`);
  const view = await readSurfaceAfter(page, { context }, p => p.evaluate(() => {
    const [save, remove, hidden] = document.querySelectorAll('button');
    save.disabled = false;
    save.style.transform = 'translateY(-14px)';
    remove.style.transform = hidden.style.transform = 'translateX(140px)';
  }));
  assert.deepEqual(targetChanges(view), []);
});

test('a focused modal keeps the point sample for its commands even with a separate backdrop', async () => {
  await page.setContent(`<style>
    body{margin:0} main button {width:12px;height:12px;font-size:0;padding:0}
    aside {position:fixed;inset:0;background:#0005}
    section {position:fixed;left:100px;top:160px;background:white}
    section button, section input {display:block;width:140px;height:40px;box-sizing:border-box}
    section div {position:absolute;top:40px;width:100%;height:40px;background:gray}
    </style><main>${'<button>Behind</button>'.repeat(200)}</main>
    <aside></aside><section role="dialog" aria-modal="true">
    <input><button onclick="this.textContent='done'">Secret</button><div></div></section>`);
  await page.locator('input').focus();
  for (const scope of ['body', 'section']) {
    const hits = await obstructions(scope);
    assert.deepEqual(hits.map(q => q.pointPx), [[170, 220]]);
    await page.mouse.click(...hits[0].pointPx);
    assert.equal(await page.locator('section button').innerText(), 'Secret');
    await page.locator('input').focus();
  }
  const view = await readSurfaceAfter(page, { context }, p => p.locator('section div').evaluate(el => el.remove()));
  assert.deepEqual(view.review.filter(q => q.kind === 'covered-target'), []);
  await page.mouse.click(170, 220);
  assert.equal(await page.locator('section button').innerText(), 'done');
});

test('a nonmodal panel or an unfocused modal declaration does not silence unrelated obstructions', async () => {
  for (const modal of [true, false]) {
    await page.setContent(`<style>
      button,aside{position:absolute;left:0;top:180px;width:100px;height:40px}
    </style><button>Pick</button><aside>Help</aside>
      <div role="dialog" aria-modal="${modal}"><input></div>`);
    await page.locator(modal ? 'button' : 'input').focus();
    assert.deepEqual((await obstructions()).map(q => q.pointPx), [[50, 200]]);
  }
});

test('a command enabled outside its frame was not previously available', async () => {
  await page.setContent(`<section style="height:40px;overflow:hidden">
    <div style="height:80px"></div><button disabled>Export</button></section>`);
  const view = await readSurfaceAfter(page, { context }, p => p.locator('button').evaluate(e => e.disabled = false));
  assert.deepEqual(targetChanges(view).map(q => q.kind), ['clipped-target']);
});

test('many disabled candidates cannot hide a new clip or a visible movement', async () => {
  await page.setContent(`<style>button{width:12px;padding:0;height:12px}
    section{height:40px;overflow:hidden}</style>
    ${'<button disabled></button>'.repeat(150)}
    <main><button></button></main><section hidden><div style="height:80px"></div><button></button></section>`);
  const view = await readSurfaceAfter(page, { context }, p => p.evaluate(() => {
    document.querySelector('main').style.transform = 'translateX(120px)';
    document.querySelector('section').hidden = false;
  }));
  assert.ok(view.omitted > 0);
  assert.deepEqual(targetChanges(view).map(q => q.kind), ['moved-target', 'clipped-target']);
});

test('closing a modal does not make an old background clip new', async () => {
  await page.setContent(`<section style="height:40px;overflow:hidden">
    <div style="height:80px"></div><button>Export</button></section>
    <aside style="position:fixed;inset:0"><div role="dialog" aria-modal="true"><input></div></aside>`);
  await page.locator('input').focus();
  const view = await readSurfaceAfter(page, { context }, p => p.locator('aside').evaluate(e => e.remove()));
  assert.deepEqual(targetChanges(view), []);
});

test('a popup linked from a modal stays in the sample while an unrelated list stays behind', async () => {
  for (const link of ['aria-controls', 'aria-owns']) {
    await page.setContent(`<style>button{display:block;width:120px;height:40px}
      aside{position:fixed;inset:0;background:#0005}
      section,article{position:fixed;left:100px;top:200px;background:white}
      article{top:260px}article span{position:absolute;inset:0}</style>
      <main role="listbox">${'<button role="option">Behind</button>'.repeat(6)}</main>
      <aside></aside><section role="alertdialog" aria-modal="true">
      <input role="combobox" aria-expanded="true" ${link}="missing results"></section>
      <article id="results" role="tree"><button onclick="this.textContent='done'">Secret</button><span></span></article>`);
    await page.locator('input').focus();
    const hits = await obstructions();
    assert.deepEqual(hits.map(q => q.pointPx), [[160, 280]]);
    await page.mouse.click(...hits[0].pointPx);
    assert.equal(await page.locator('article button').innerText(), 'Secret');
    await page.locator('article span').evaluate(e => e.remove());
    await page.mouse.click(...hits[0].pointPx);
    assert.equal(await page.locator('article button').innerText(), 'done');
  }
});

test('a modal form can own a native popup even when its fields shadow DOM methods', async () => {
  await page.setContent(`<style>
    [popover]{position:fixed;inset:240px auto auto 50px;padding:0;border:0;margin:0}
    [popover] button{display:block;width:100px;height:40px}
    [popover] span{position:absolute;inset:0}
    </style>
    <form role="dialog" aria-modal="true">
      <input type="hidden" name="querySelectorAll"><input type="hidden" name="getAttribute">
      <button type="button" popovertarget="extra">More</button></form>
    <div popover id="extra"><button>Action</button><span></span></div>`);
  const [x, y] = await page.evaluate(() => {
    const r = document.querySelector('form button').getBoundingClientRect();
    return [r.left + r.width / 2, r.top + r.height / 2];
  });
  await page.mouse.click(x, y);
  assert.equal(await page.locator('#extra').isVisible(), true);
  assert.equal(await page.evaluate(() => document.activeElement.tagName), 'BUTTON');
  assert.deepEqual((await obstructions()).map(q => q.pointPx), [[100, 260]]);
});

test('named forms cannot hide document methods, active focus or an owned popup', async () => {
  const names = ['querySelectorAll', 'getElementById', 'getElementsByTagName', 'createRange',
    'createTreeWalker', 'createElement', 'elementFromPoint', 'elementsFromPoint',
    'documentElement', 'body', 'activeElement'];
  const p = await browser.newPage({ viewport: { width: 390, height: 720 } });
  try {
    await p.setContent(`<style>article { position:relative; width:150px }
      article button { width:120px; height:40px } article span { position:absolute; inset:0 }</style>
      <section role="dialog" aria-modal="true" aria-controls="popup">
        <button id="open">Choices</button></section>
      <article id="popup"><button>Pick</button><span></span></article>
      ${names.map(name => `<form name="${name}"></form>`).join('')}`);
    const scope = 'body';
    const paired = await readSurfaceAfter(p, { context, scope }, q => q.keyboard.press('Tab'));
    const direct = await readSurface(p, { context, scope });
    for (const view of [paired, direct]) {
      const hits = view.review.filter(q => q.kind?.endsWith('-target'));
      assert.deepEqual(hits.map(q => [q.kind, q.basis]), [['covered-target', 'control']]);
    }
    const indicator = await indicatorStyle(p, { context, target: '#open' });
    assert.equal(indicator.active, true);
    assert.equal(indicator.focusVisible, true);
  } finally { await p.close(); }
});

test('the loss of a newly opened command can be caused by its own frame', async () => {
  for (const overflow of ['hidden', 'clip', 'auto', 'visible']) {
    await page.setContent(`<style>body{margin:0}section{width:200px;height:64px;overflow:${overflow}}
        button{display:block;width:120px;height:40px} [hidden]{display:none}</style>
      <section><button onclick="this.nextElementSibling.hidden=false">Meaning</button>
      <div hidden><p>Text</p><button onclick="this.textContent='done'">Secret</button></div></section>`);
    const result = await readSurfaceAfter(page, { context, scope: 'section' }, async p => {
      await p.locator('section > button').click();
    });
    const lost = targetChanges(result);
    if (overflow === 'visible' || overflow === 'auto') {
      assert.deepEqual(lost, []);
      continue;
    }
    assert.deepEqual(lost.map(q => q.kind), ['clipped-target']);
    assert.equal(lost[0].axis, 'y');
    assert.doesNotMatch(JSON.stringify(lost), /secret/i);
    await page.mouse.click(...lost[0].pointPx);
    const action = page.locator('div button');
    assert.equal(await action.innerText(), 'Secret');
    assert.equal(await page.locator('section').evaluate(s => s.scrollTop), 0);
    // A clipped command already known before the action is not newly lost.
    assert.deepEqual(targetChanges(await readSurfaceAfter(page, { context }, async () => {})), []);
    await page.locator('section').evaluate(s => s.style.overflow = 'visible');
    await page.mouse.click(...lost[0].pointPx);
    assert.equal(await action.innerText(), 'done');
  }
});

test('Tab can reach a command whose entire frame collapsed before focus arrived', async () => {
  for (const [axis, size] of [['x', 'width: 0'], ['y', 'height: 0'], ['y', 'height: 1px']]) {
    await page.setContent(`<style>section { ${size}; overflow: clip }
      button { display: block; width: 140px; height: 40px }</style>
      <button>Choose</button><section><button onclick="document.querySelector('output').value='changed'">
        Private command</button></section><output>idle</output>`);
    const command = page.locator('section button');
    await page.locator('body > button').focus();
    assert.deepEqual(targetChanges(await readSurface(page, { context })), []);
    const view = await readSurfaceAfter(page, { context }, p => p.keyboard.press('Tab'));
    assert.ok(await command.evaluate(e => e === document.activeElement && e.matches(':focus-visible')));
    const box = await command.boundingBox();
    const point = [box.x + box.width / 2, box.y + box.height / 2];
    assert.equal(await command.evaluate((e, at) => e.contains(document.elementFromPoint(...at)), point), false);
    for (const reading of [view, await readSurface(page, { context, scope: 'section' })]) {
      const questions = targetChanges(reading);
      assert.equal(questions.length, 1);
      const [q] = questions;
      assert.equal(q.kind, 'clipped-target');
      assert.equal(q.basis, 'focus');
      assert.equal(q.axis, axis);
      assert.deepEqual(q.pointPx, point);
      assert.match(q.question, /focus/i);
      assert.doesNotMatch(JSON.stringify(reading), /Private command/);
    }
    assert.equal(await page.locator('output').innerText(), 'idle');
    await page.keyboard.press('Enter');
    assert.equal(await page.locator('output').innerText(), 'changed');
    await page.locator('section').evaluate(s => { s.style.overflow = 'visible'; });
    assert.deepEqual(targetChanges(await readSurface(page, { context })), []);
  }
});

test('a remaining label must not erase the loss of a visible button', async () => {
  await page.setContent(`<style>button { display:block; width:120px; height:40px }
    section { height:45px; overflow:clip }
    section:focus-within button { transform:translateY(60px) }
    label { display:block; margin-top:180px }</style>
    <button>Start</button><section><button id="cmd">Send</button></section>
    <label for="cmd">Send here</label>`);
  const hits = () => page.locator('#cmd').evaluate(e => {
    const rect = e.getBoundingClientRect();
    return e.contains(document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2));
  });
  await page.locator('body > button').focus();
  assert.ok(await hits());
  const view = await readSurfaceAfter(page, { context }, p => p.keyboard.press('Tab'));
  assert.ok(await page.locator('#cmd:focus-visible').count());
  assert.equal(await hits(), false);
  assert.deepEqual(targetChanges(view).map(q => [q.kind, q.basis]), [['clipped-target', 'focus']]);
  assert.deepEqual(targetChanges(await readSurface(page, { context })), []);
});

test('reading a clipped custom command never consults its application labels', async () => {
  await page.setContent(`<button>Start</button>
    <section style="height:0;overflow:clip">
      <x-command role="button" tabindex="0" style="display:block;width:120px;height:40px">
        Private command</x-command>
    </section>
    <script>
      customElements.define('x-command', class extends HTMLElement {
        get labels() { this.reads++; return ['Private label']; }
      });
      document.querySelector('x-command').reads = 0;
    </script>`);
  await page.locator('button').focus();
  const view = await readSurfaceAfter(page, { context }, p => p.keyboard.press('Tab'));
  assert.equal(await page.locator('x-command:focus-visible').count(), 1);
  for (const reading of [view, await readSurface(page, { context })]) {
    assert.deepEqual(targetChanges(reading).map(q => q.kind), ['clipped-target']);
    assert.doesNotMatch(JSON.stringify(reading), /Private/);
  }
  assert.equal(await page.locator('x-command').evaluate(e => e.reads), 0);
});

test('label and control associations use the platform even when components reuse the names', async () => {
  await page.setContent(`<button>Start</button>
    <section style="height:0;overflow:clip"><button id="cmd">Send</button></section>
    <label for="cmd" style="display:block;margin-top:100px">Send here</label>
    <form name="getElementsByTagName"></form>
    <input type="checkbox" id="keep"><label for="keep">Keep this</label>
    <script>
      window.reads = [];
      for (const el of document.querySelectorAll('button, input, label')) {
        for (const name of ['control', 'labels', 'tabIndex']) {
          Object.defineProperty(el, name, { get() { reads.push(name); return []; } });
        }
      }
    </script>`);
  await page.locator('body > button').focus();
  const view = await readSurfaceAfter(page, { context }, p => p.keyboard.press('Tab'));
  assert.equal(await page.locator('#cmd:focus-visible').count(), 1);
  assert.deepEqual(targetChanges(view), []);
  assert.deepEqual(targetChanges(await readSurface(page, { context })), []);
  assert.deepEqual(await page.evaluate(() => window.reads), []);
});

test('keyboard commands can be clipped even when pointer or accessibility lookup skips them', async () => {
  for (const [attrs, rule] of [
    ['', 'pointer-events:none'],
    ['aria-hidden="true"', ''],
    ['aria-hidden="true"', 'pointer-events:none'],
  ]) {
    await page.setContent(`<style>button { display:block; width:150px; height:40px }
      section { height:0; overflow:clip }</style>
      <button>Start</button><section ${attrs}><button style="${rule}"
        onclick="document.querySelector('output').value='changed'">Private action</button></section>
      <output>idle</output>`);
    await page.locator('body > button').focus();
    assert.deepEqual(targetChanges(await readSurface(page, { context })), []);
    const paired = await readSurfaceAfter(page, { context }, p => p.keyboard.press('Tab'));
    const direct = await readSurface(page, { context });
    assert.equal(await page.locator('section button:focus-visible').count(), 1);
    for (const view of [paired, direct]) {
      assert.deepEqual(targetChanges(view).map(q => [q.kind, q.basis, q.axis]),
        [['clipped-target', 'focus', 'y']]);
      assert.equal(view.omitted, 0);
      assert.doesNotMatch(JSON.stringify(view), /Private action/);
    }
    assert.equal(await page.locator('output').innerText(), 'idle');
    await page.keyboard.press('Enter');
    assert.equal(await page.locator('output').innerText(), 'changed');
  }
});

test('a pointer miss alone cannot establish that the keyboard command is invisible', async () => {
  const p = await browser.newPage({ viewport: { width: 390, height: 720 } });
  try {
    await p.setContent(`<style>section {height:0; overflow:clip}
      section button {width:140px; height:40px; pointer-events:none; position:fixed; top:90px}</style>
      <button>Start</button><section><button>Apply</button></section>`);
    await p.evaluate(() => {
      window.counts = [0, 0];
      window.IntersectionObserver = class extends IntersectionObserver {
        observe(el) { window.counts[0]++; super.observe(el); }
        disconnect() { window.counts[1]++; super.disconnect(); }
      };
    });
    await p.keyboard.press('Tab');
    await readSurface(p, { context });
    assert.deepEqual(await p.evaluate(() => window.counts), [0, 0]);
    const view = await readSurfaceAfter(p, { context }, q => q.keyboard.press('Tab'));
    assert.equal(await p.locator('section button:focus-visible').count(), 1);
    assert.deepEqual(targetChanges(view), []);
    assert.equal(view.omitted, 0);
    assert.deepEqual(await p.evaluate(() => window.counts), [1, 1]);
    await p.locator('section button').evaluate(e => { e.style.position = 'static'; });
    const clipped = await readSurface(p, { context });
    assert.deepEqual(targetChanges(clipped).map(q => q.kind), ['clipped-target']);
    assert.deepEqual(await p.evaluate(() => window.counts), [2, 2]);
  } finally { await p.close(); }
});

test('a change of clipping context can leave the focused rectangle unchanged', async () => {
  for (const wasFixed of [false, true]) {
    const p = await browser.newPage({ viewport: { width: 390, height: 720 } });
    try {
      await p.setContent(`<style>body {margin:0} section {height:0; overflow:clip}
        button {display:block; width:120px; height:40px}
        #cmd {pointer-events:none; ${wasFixed ? 'position:fixed; left:0; top:40px' : ''}}</style>
        <button>Start</button><section><button id="cmd">Action</button></section>`);
      await p.keyboard.press('Tab');
      const box = await p.locator('#cmd').boundingBox();
      await p.evaluate(fixed => {
        const Native = IntersectionObserver;
        // A component responds to the same entry before the reader sees it.
        window.IntersectionObserver = class extends Native {
          constructor(deliver) {
            super(entries => {
              const cmd = entries[0].target;
              if (fixed) cmd.style.position = 'static';
              else cmd.parentElement.style.height = '60px';
              deliver(entries);
            });
          }
        };
      }, wasFixed);
      const view = await readSurfaceAfter(p, { context }, q => q.keyboard.press('Tab'));
      assert.deepEqual(await p.locator('#cmd:focus-visible').boundingBox(), box);
      assert.deepEqual(targetChanges(view), []);
      assert.equal(view.omitted, 1);
      const after = await readSurface(p, { context });
      assert.equal(targetChanges(after).length, Number(wasFixed));
      assert.equal(after.omitted, 0);
    } finally { await p.close(); }
  }
});

test('missing intersection callbacks are bounded even with the page clock stopped', async () => {
  const p = await browser.newPage({ viewport: { width: 390, height: 720 } });
  let timer;
  try {
    await p.clock.install({ time: new Date('2026-01-01T10:00:00Z') });
    await p.clock.pauseAt(new Date('2026-01-01T10:00:01Z'));
    await p.setContent(`<button>Start</button>
      <section style="height:0;overflow:clip"><button style="pointer-events:none">Send</button></section>`);
    await p.evaluate(() => {
      window.stopped = 0;
      window.IntersectionObserver = class {
        observe() {}
        disconnect() { window.stopped++; }
      };
    });
    await p.keyboard.press('Tab');
    const read = readSurfaceAfter(p, { context }, q => q.keyboard.press('Tab'));
    const view = await Promise.race([read, new Promise(resolve => { timer = setTimeout(resolve, 2000); })]);
    assert.ok(view, 'the read depends on the page clock');
    assert.deepEqual(targetChanges(view), []);
    assert.equal(view.omitted, 1);
    assert.equal(await p.evaluate(() => window.stopped), 1);
  } finally { clearTimeout(timer); await p.close(); }
});

test('unmeasured or stale keyboard clipping stays inconclusive and releases its observer', async () => {
  const p = await browser.newPage({ viewport: { width: 390, height: 720 } });
  try {
    for (const failure of ['no observer', 'constructor', 'observe', 'timeout', 'focus', 'layout']) {
      await p.goto('about:blank');
      await p.setContent(`<button>Start</button>
        <section style="height:0;overflow:clip"><button style="pointer-events:none">Send</button></section>`);
      await p.evaluate(mode => {
        window.disconnected = 0;
        window.IntersectionObserver = mode === 'no observer' ? undefined : class extends IntersectionObserver {
          constructor(callback) {
            if (mode === 'constructor') throw new Error('unavailable');
            super(callback);
          }
          observe(el) {
            if (mode === 'observe') throw new Error('observation unavailable');
            if (mode === 'timeout') return;
            super.observe(el);
            if (mode === 'focus') document.querySelector('button').focus();
            if (mode === 'layout') el.style.transform = 'translateY(12px)';
          }
          disconnect() { window.disconnected++; super.disconnect(); }
        };
      }, failure);
      await p.keyboard.press('Tab');
      const view = await readSurfaceAfter(p, { context }, q => q.keyboard.press('Tab'));
      assert.deepEqual(targetChanges(view), [], failure);
      assert.equal(view.omitted, 1, failure);
      assert.equal(await p.evaluate(() => window.disconnected),
        ['no observer', 'constructor'].includes(failure) ? 0 : 1);
    }
  } finally { await p.close(); }
});

test('a collapsed frame alone does not establish a lost keyboard command', async () => {
  for (const content of [
    '<section inert><button>Later</button></section><button>Next</button>',
    '<section aria-hidden="true"><button tabindex="-1">Later</button></section><button>Next</button>',
    '<section><input type="checkbox" id="toggle"></section><label for="toggle">Keep</label>',
    '<section><button id="linked">Save</button></section><label for="linked">Save here</label>',
    '<section class="reveal"><a href="#main">Skip</a></section>',
    '<section><button style="position:fixed;top:80px">Visible</button></section>',
  ]) {
    await page.setContent(`<style>section { height: 0; overflow: clip }
      .reveal:focus-within { height: auto }
      label { display:block; margin-top:60px }
      body:focus-within label { outline: solid 2px }</style>
      <button>Start</button>${content}<main id="main"></main>`);
    await page.locator('body > button').first().focus();
    const view = await readSurfaceAfter(page, { context }, p => p.keyboard.press('Tab'));
    const focus = page.locator(':focus-visible');
    if (await page.locator('label').count()) {
      assert.equal(await focus.getAttribute('id'), await page.locator('label').getAttribute('for'));
      assert.ok(await page.locator('label').isVisible());
    } else {
      assert.ok(['Next', 'Skip', 'Visible'].includes(await focus.innerText()), content);
    }
    assert.deepEqual(targetChanges(view), [], content);
    assert.deepEqual(targetChanges(await readSurface(page, { context })), [], content);
  }
});

test('keep intended scrolling, harmless shifts and unavailable controls out of the follow-up', async () => {
  await page.setContent(`<style>main{width:240px;height:180px;overflow:auto}
      button{display:block;width:180px;height:40px}section{height:30px;overflow:hidden}</style>
    <main><div style="height:60px"></div><button>Pick</button><div style="height:300px"></div></main>
    <button id="nudge">Tiny</button>
    <section hidden><div style="height:60px"></div><button aria-hidden="true">Hidden</button>
    <button disabled>Disabled</button><button inert>Locked</button></section>`);
  const result = await readSurfaceAfter(page, { context }, async p => p.evaluate(() => {
    document.querySelector('main').scrollTop = 45;
    document.querySelector('#nudge').style.transform = 'translateY(4px)';
    document.querySelector('section').hidden = false;
  }));
  assert.deepEqual(targetChanges(result), []);
  assert.equal(await page.locator('main').evaluate(e => e.scrollTop), 45);
});

test('a moving grid leaves room for a different missed action', async () => {
  await page.setContent(`<style>body{margin:0}button{width:50px;height:30px}
    main,aside{display:flex;gap:4px}</style>
    <main>${'<button>Cell</button>'.repeat(6)}</main><aside style="margin-top:100px"><button>Next</button></aside>`);
  const result = await readSurfaceAfter(page, { context }, p => p.evaluate(() => {
    document.querySelector('main').style.transform = 'translateY(50px)';
    document.querySelector('aside').style.transform = 'translateX(80px)';
  }));
  assert.deepEqual(targetChanges(result).map(q => [q.pointPx, q.nowPx, q.count]),
    [[[25, 15], [25, 65], 6], [[25, 145], [105, 145], 1]]);
});

test('a moving list points to the peer under the old center without losing focus or group size', async () => {
  const setup = async focus => {
    await page.setContent(`<style>body{margin:0}button,span{display:block;width:120px;height:52px;padding:0;border:0}</style>
      <section><button aria-pressed="true">Mode</button></section>
      <main>${Array.from({ length: 7 }, (_, i) =>
        `<button onclick="document.title='${i}'"><span>Secret</span></button>`).join('')}</main>`);
    if (focus) await page.locator('section button').focus();
  };
  let calls = 0;
  const move = p => p.evaluate(() => { document.body.style.transform = 'translateY(52px)'; });
  await setup(false);
  const view = await readSurfaceAfter(page, { context }, p => { calls++; return move(p); });
  assert.equal(calls, 1);
  assert.equal(await page.title(), '');
  assert.doesNotMatch(JSON.stringify(view), /secret/i);
  const hits = targetChanges(view);
  assert.deepEqual(hits.map(q => [q.kind, q.pointPx, q.nowPx, q.count, q.basis]),
    [['moved-target', [60, 130], [60, 182], 8, 'control']]);
  assert.equal(view.omitted, 0);
  await page.mouse.click(...hits[0].pointPx);
  assert.equal(await page.title(), '0');
  await setup(false);
  await move(page);
  await page.mouse.click(...hits[0].nowPx);
  assert.equal(await page.title(), '1');
  await setup(true);
  const focused = targetChanges(await readSurfaceAfter(page, { context }, move));
  assert.deepEqual(focused.map(q => [q.basis, q.pointPx, q.count]), [['focus', [60, 26], 8]]);
});

test('a label can reach a later peer while an unavailable control cannot win the example', async () => {
  const cases = ['disabled', 'aria-disabled="true"', 'inert', 'aria-hidden="true"'].map(attr =>
    `<button hidden style="left:90px" ${attr}>Unavailable</button>`);
  cases.push(`<div hidden role="button" style="left:90px" onclick="document.title='parent'">
    <button disabled style="left:0">Unavailable</button></div>`);
  for (const blocked of cases) {
    await page.setContent(`<style>body{margin:0}button,label,input,div{position:absolute;top:0;width:80px;height:40px;margin:0;padding:0;border:0}</style>
      <button style="left:0">One</button><button style="left:90px">Two</button><button style="left:180px">Three</button>
      ${blocked}
      <label hidden style="left:180px" for="peer">Pick</label>
      <input id="peer" type="checkbox" style="left:280px">`);
    const hits = targetChanges(await readSurfaceAfter(page, { context }, p => p.evaluate(() => {
      for (const e of document.querySelectorAll('body > button:not([hidden])')) e.style.top = '100px';
      for (const e of document.querySelectorAll('[hidden]')) e.hidden = false;
    })));
    await page.mouse.click(130, 20);
    assert.equal(await page.title(), '');
    assert.deepEqual(hits.map(q => [q.pointPx, q.count]), [[[220, 20], 3]], blocked);
    await page.mouse.click(...hits[0].pointPx);
    assert.equal(await page.locator('#peer').isChecked(), true);
  }
});

test('the next view cannot match another node, a different viewport or a scrolled page by accident', async () => {
  await page.setContent('<button style="margin-top:90px">Next</button><main style="height:1200px"></main>');
  const moved = action => readSurfaceAfter(page, { context }, action).then(targetChanges);
  assert.deepEqual(await moved(p => p.evaluate(() => window.scrollTo(0, 60))), []);
  assert.deepEqual(await moved(p => p.evaluate(() => {
    document.querySelector('button').outerHTML = '<button style="margin-top:160px">Next</button>';
  })), []);
  try {
    assert.deepEqual(await moved(async p => {
      await p.setViewportSize({ width: 430, height: 720 });
      await p.evaluate(() => document.querySelector('button').style.marginTop = '220px');
    }), []);
  } finally { await page.setViewportSize({ width: 390, height: 720 }); }
});

test('a change in scroll position cannot date a clip, and hidden commands are not follow-ups', async () => {
  await page.setContent(`<style>section{margin-top:100px;height:60px;overflow:hidden}
    button{display:block;width:120px;height:40px}</style>
    <section><button>Top</button><div style="height:130px"></div></section>
    <div aria-hidden="true"><button>Hidden</button></div>
    <section style="margin-top:600px"><div style="height:80px"></div><button>Old clip</button></section>`);
  const after = act => readSurfaceAfter(page, { context }, p => p.evaluate(act)).then(targetChanges);
  assert.deepEqual(await after(() => { document.querySelector('section').scrollTop = 60; }), []);
  assert.deepEqual(await after(() => { document.querySelector('[aria-hidden]').style.marginLeft = '150px'; }), []);
  assert.deepEqual(await after(() => window.scrollTo(0, 670)), []);
});

test('use the actual former hit even when part of the target remains visible', async () => {
  for (const kind of ['overlay', 'edge', 'wrapper']) {
    await page.setContent(`<style>body{margin:0}button{width:120px;height:40px}
      aside{position:absolute;inset:0 auto auto 0;width:70px;height:40px;z-index:2}</style>
      <section><button>Continue</button></section><aside hidden></aside>`);
    const changed = await readSurfaceAfter(page, { context }, p => p.evaluate(kind => {
      const button = document.querySelector('button');
      if (kind === 'overlay') {
        button.style.transform = 'translateX(30px)';
        document.querySelector('aside').hidden = false;
      } else if (kind === 'edge') {
        button.parentElement.style.cssText = 'height:60px;overflow:hidden';
        button.style.transform = 'translateY(45px)';
      } else {
        const wrapper = document.createElement('div');
        wrapper.style.paddingTop = '60px';
        button.replaceWith(wrapper);
        wrapper.append(button);
      }
    }, kind));
    const hits = targetChanges(changed);
    assert.deepEqual(hits.map(q => [q.kind, q.pointPx, q.nowHits]), [['moved-target', [60, 20], kind !== 'edge']]);
    assert.equal(await page.evaluate(() => document.elementFromPoint(60, 20).localName === 'button'), false);
  }
});

test('hidden rows must not consume the budget for an exposed control under a bar', async () => {
  await page.setContent(`<style>section{position:relative;height:40px;overflow:auto}
      section button{position:absolute;top:80px} main{position:relative}
      aside{position:absolute;inset:0;background:white}</style>
    <section>${'<button></button>'.repeat(150)}</section>
    <main><button>Choice</button><aside>Bar</aside></main>`);
  const original = await obstructions();
  assert.equal(original.length, 1);
  const view = await readSurfaceAfter(page, { context }, async () => {});
  assert.deepEqual(view.review.filter(q => q.kind === 'covered-target'), original);
  assert.deepEqual(targetChanges(view), []);
});

test('validate inputs before the only action and preserve its failure', async () => {
  let calls = 0;
  const fail = async () => { calls++; throw Error('action failed'); };
  await assert.rejects(readSurfaceAfter(page, { context: {} }, fail), /build/);
  await assert.rejects(readSurfaceAfter(page, { context, scope: 'missing' }, fail), /one target/);
  await assert.rejects(readSurfaceAfter(page, { context }), /function/);
  assert.equal(calls, 0);
  await assert.rejects(readSurfaceAfter(page, { context }, fail), /action failed/);
  assert.equal(calls, 1);
});

test('release each in-page handle once after success, a rejected action or an error', async () => {
  await page.setContent('<main><button>Enable</button></main>');
  const disposals = [];
  let failRelease;
  const instrumented = new Proxy(page, {
    get(object, key) {
      if (key !== 'evaluateHandle') return Reflect.get(object, key);
      return async (...args) => {
        const handle = await object.evaluateHandle(...args);
        const release = handle.dispose.bind(handle);
        const index = disposals.push(0) - 1;
        handle.dispose = async () => {
          disposals[index]++;
          await release();
          if (failRelease === index) throw new Error('result release failed');
        };
        return handle;
      };
    },
  });
  const read = action => readSurfaceAfter(instrumented, { context, scope: 'main' }, action);
  await read(async () => {});
  assert.deepEqual(disposals, [1, 1]); // Both the starting points and the result.
  await assert.rejects(read(() => { throw Error('before effect'); }), /before effect/);
  assert.deepEqual(disposals, [1, 1, 1]);
  failRelease = disposals.length + 1;
  await assert.rejects(read(async () => {}), /result release failed/);
  assert.deepEqual(disposals, [1, 1, 1, 1, 1]);
  await assert.rejects(read(p => p.locator('main').evaluate(e => e.remove())), /one target/);
  assert.deepEqual(disposals, [1, 1, 1, 1, 1, 1]);
});

const obstructions = async (scope = 'body') => {
  const view = await readSurface(page, { context, scope });
  assert.doesNotMatch(JSON.stringify(view.review), /secret/i);
  return view.review.filter(q => q.kind === 'covered-target');
};

test('a pinned bar catches the next choice before another action can scroll it into view', async () => {
  await page.setContent(`<style>
    body { margin: 0 } main { height: 128px; overflow: auto }
    header,button { display: block; width: 100%; height: 40px }
    header { position: sticky; top: 0; background: white }
  </style><main><header>Tools</header>
    <button aria-pressed="true" onclick="this.textContent='done'">Secret</button>
    <div style="height:300px"></div></main>`);
  assert.deepEqual(await obstructions(), []);
  const top = await page.locator('main').evaluate(el => el.scrollTop = 40);
  const hits = await obstructions();
  assert.equal(hits.length, 1);
  assert.equal(hits[0].basis, 'current');
  assert.deepEqual(hits[0].pointPx, [195, 20]);
  assert.equal(await page.locator('main').evaluate(el => el.scrollTop), top);
  await page.mouse.click(...hits[0].pointPx);
  assert.equal(await page.locator('button').innerText(), 'Secret');
  await page.locator('header').evaluate(el => el.style.position = 'static');
  assert.deepEqual(await obstructions(), []);
  await page.mouse.click(...hits[0].pointPx);
  assert.equal(await page.locator('button').innerText(), 'done');
});

test('a focused field and an overlapping action can have different receivers', async () => {
  await page.setContent(`<style>
    button,input,aside { position: absolute; left: 40px; top: 30px; width: 120px; height: 32px }
    aside { background: white } button { top: 90px } button + button { left: 95px }
  </style><main><input value="secret"></main><aside>Help</aside>
    <button>First</button><button onclick="this.textContent='done'">Second</button>`);
  await page.keyboard.press('Tab');
  const hits = await obstructions();
  assert.deepEqual(hits.map(q => q.basis), ['focus', 'control']);
  assert.deepEqual(await obstructions('main'), hits.slice(0, 1));
  assert.equal(await page.evaluate(() => document.activeElement.tagName), 'INPUT');
  await page.mouse.click(...hits[1].pointPx);
  assert.equal(await page.locator('button').last().innerText(), 'done');
});

test('skip real labels, descendants, disabled background, clipping and intentional popup layers', async () => {
  await page.setContent(`<style>
    section { position: relative; width: 96px; height: 36px }
    section > * { box-sizing: border-box; position: absolute; inset: 0; width: 100%; height: 100%; margin: 0 }
  </style><section><button><b>Inside</b></button></section>
    <section><input id="toggle" type="checkbox"><label for="toggle"><span>Choose</span></label></section>
    <section><button disabled>Busy</button><span>Wait</span></section>
    <section><button aria-disabled="true">Busy</button><span>Wait</span></section>
    <section><button inert>Locked</button><span>Wait</span></section>
    <section><button>Options</button><div role="menu"><button>Recent</button></div></section>
    <section style="overflow:hidden"><button style="top:28px">More</button></section>
    <dialog>Secret <button>OK</button></dialog>`);
  assert.deepEqual(await obstructions(), []);
  await page.locator('label').click();
  assert.equal(await page.locator('input').isChecked(), true);
  await page.locator('dialog').evaluate(el => el.showModal());
  assert.deepEqual(await obstructions(), []);
});

test('a dense grid cannot displace an obscured focus target or hide the sampling limit', async () => {
  await page.setContent(`<style>button { width: 10px; height: 10px; padding: 0 }
    aside { position: fixed; inset: 0; background: white }</style>
    ${'<button></button>'.repeat(169)}<input value="secret"><aside>Help</aside>`);
  await page.locator('input').focus();
  const view = await readSurface(page, { context });
  const targets = view.review.filter(q => q.kind === 'covered-target');
  assert.equal(targets[0].basis, 'focus');
  assert.equal(targets.length, 4);
  assert.ok(view.omitted >= 166);
  assert.doesNotMatch(JSON.stringify(view.review), /secret/i);
});

test('a form receiving the point can have controls named after DOM methods', async () => {
  await page.setContent(`<style>form,button{position:absolute;inset:0;width:120px;height:40px}</style>
    <main><button>Continue</button></main><form><input type=hidden name=closest></form>`);
  assert.equal((await obstructions()).length, 1);
  assert.equal((await obstructions('main')).length, 1);
  await page.locator('input').evaluate(input => input.name = 'getBoundingClientRect');
  assert.equal((await obstructions('main')).length, 1);
  assert.equal((await obstructions()).length, 1);
  await page.evaluate(() => {
    const form = document.querySelector('form');
    form.setAttribute('aria-current', 'step');
    form.querySelector('input').name = 'contains';
  });
  assert.equal((await obstructions()).length, 1);
});

test('a link inside a label receives the click instead of toggling its checkbox', async () => {
  await page.setContent(`<style>
    input,label,a,span { position:absolute; inset:0; width:100px; height:40px; margin:0 }
  </style><input type="checkbox" id="choice"><label for="choice">
    <a href="#help"><span>Help</span></a></label>`);
  const hits = await obstructions();
  assert.equal(hits.length, 1);
  await page.mouse.click(...hits[0].pointPx);
  assert.equal(await page.locator('input').isChecked(), false);
  assert.equal(await page.evaluate(() => location.hash), '#help');
});

test('a changing fill can carry a decision even without a control or state attribute', async () => {
  const sample = async (second, style = '') => {
    await page.setContent(`<style>span { display:inline-block; padding:4px } .flag { background:mistyrose }
      ${style}</style><main><article>Alpha <div><span>secret-1</span><span>other</span></div></article>
      <article>Beta <div>${second}<span>other</span></div></article></main>`);
    const view = await readSurface(page, { context });
    const cues = view.review.filter(q => q.kind === 'state-cues');
    assert.doesNotMatch(JSON.stringify(cues), /secret|flag|mistyrose/);
    return cues;
  };
  const flagged = '<span class="flag">secret-1</span>';
  const [cue] = await sample(flagged);
  assert.equal(cue.basis, 'paint');
  assert.ok(cue.atPx[1][1] > cue.atPx[0][1]);
  assert.deepEqual(await sample('<span class="flag">secret-1 waiting</span>'), []);
  for (const style of ['.flag{background:none}', '.flag{display:none}', '.flag{font-weight:bold}',
    '.flag::before{content:"!"}', '.flag{background-image:linear-gradient(black,white)}']) {
    assert.deepEqual(await sample(flagged, style), [], style);
  }
});

test('different declared states prompt inspection of the visible distinction, one per local group', async () => {
  await page.setContent(`<div role="tablist"><button role="tab" aria-selected="true">East</button>
    <button role="tab" aria-selected="false">North</button>
    <button role="tab" aria-selected="false">West</button></div>`);
  const cues = async () => (await readSurface(page, { context })).review.filter(q => q.kind === 'state-cues');
  assert.deepEqual((await cues()).map(q => q.basis), ['state']);
  await page.addStyleTag({ content: '[aria-selected=true]{color:navy}' });
  assert.deepEqual((await cues()).map(q => q.basis), ['paint']);
  await page.addStyleTag({ content: '[aria-selected=true]{text-decoration:underline}' });
  assert.deepEqual(await cues(), []);
});

test('unpainted differences cannot crowd out duplicated controls', async () => {
  const view = async css => {
    await page.setContent(`<style>${css}</style>
      ${'<div><span>secret</span><span class="flag">secret</span></div>'.repeat(8)}
      <button>×</button><button>×</button>`);
    const { review, omitted } = await readSurface(page, { context });
    return [review.filter(q => q.kind === 'competing-controls').length,
      review.filter(q => q.kind === 'state-cues').length, omitted];
  };
  for (const style of ['.flag{border-color:red}', 'span{color:transparent}.flag{color:rgba(255,0,0,0)}',
    '.flag{background-color:rgba(255,0,0,0)}', 'span{border-top:1px solid}.flag{border-left-color:red}']) {
    assert.deepEqual(await view(style), [1, 0, 0], style);
  }
  assert.deepEqual(await view('span{border-top:1px solid}.flag{border-top-color:red}'), [1, 7, 1]);
});

test('each shared state and repeated mark can independently prompt a comparison', async () => {
  const cues = async (second, prefix = '') => {
    await page.setContent(`${prefix}<div><span role="treeitem" aria-selected="false"
      aria-expanded="false">A</span><span role="treeitem" aria-selected="false" ${second}</span></div>`);
    const { review } = await readSurface(page, { context });
    return review.filter(q => q.kind === 'state-cues').map(q => q.basis);
  };
  assert.deepEqual(await cues('aria-expanded="true">B'), ['state']);
  assert.deepEqual(await cues('aria-expanded="false" style="background:gold">A'), ['paint']);
  assert.deepEqual(await cues('aria-expanded="false" style="background:gold">B'), []);
  for (const style of ['opacity:0', 'clip-path:inset(50%)']) {
    const hidden = `<div style="position:absolute;${style}">${'<span>A</span>'.repeat(256)}</div>`;
    assert.deepEqual(await cues('aria-expanded="false" style="background:gold">A', hidden), ['paint']);
  }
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

test('match clipped options across nested labels only when other evidence agrees', async () => {
  const options = (width, second) => `<style>button{display:block}
    strong{display:block;width:${width}px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    </style><button><strong>Secret entrance west</strong><span>open</span></button>
    <button><strong>Secret entrance east</strong><span>${second}</span></button>`;
  assert.equal((await read(options(55, 'open')))[0]?.basis, 'clipped');
  assert.deepEqual(await read(options(55, 'closed')), []);
  assert.deepEqual(await read(options(240, 'open')), []);
});

test('repeated artwork cannot hide another decision under the comparison limit', async () => {
  const cell = '<button><svg width="12" height="12"><circle cx="6" cy="6" r="5"/></svg></button>';
  const pairs = await read(cell.repeat(12) + '<div><button>×</button><button>×</button></div>');
  assert.ok(pairs.some(pair => pair.basis === 'label'));
  assert.ok(pairs.some(pair => pair.basis === 'artwork'));
  assert.equal(pairs.length, 8);
});

test('ask about a hidden default submitter without clicking or exposing field data', async () => {
  const probe = async (before, type = 'text', after = '<button>Review</button>') => {
    await page.setContent(`${before}<form id="action" onsubmit="event.preventDefault()">
      <input type="${type}" value="secret">${after}</form>
      <script>document.querySelector('form').onsubmit = e => {
        e.preventDefault(); window.lastAction = e.submitter.textContent;
      }; window.lastAction = null;</script>`);
    const view = await readSurface(page, { context });
    assert.doesNotMatch(JSON.stringify(view.review), /secret/i);
    assert.equal(await page.evaluate(() => window.lastAction), null);
    return view.review.find(q => q.kind === 'task')?.signals.implicitSubmit?.count || 0;
  };
  const hidden = '<button hidden form="action">secret</button>';
  assert.equal(await probe(hidden), 1);
  await page.locator('input').press('Enter');
  assert.equal(await page.evaluate(() => window.lastAction), 'secret');
  assert.equal(await probe(''), 0);
  assert.equal(await probe('<button hidden>secret</button>'), 0);
  assert.equal(await probe(hidden, 'checkbox'), 0);
  assert.equal(await probe('', 'text', '<button>Review</button>' + hidden), 0);
  assert.equal(await probe(hidden, 'text', '<button type="button">Preview</button>'), 0);
});

test('a later submit action calls for comparing Enter in the field with the intended button', async () => {
  const load = () => page.setContent(`<button form="draft" onclick="event.preventDefault(); result.textContent='added'">Add row</button>
    <main><form id="draft" onsubmit="event.preventDefault(); result.textContent='saved'">
      <input type="search" value="secret">
      <button type="submit">Save</button>
    </form><output id="result">editing</output></main>`);
  const field = page.locator('input');
  const result = () => page.locator('output').innerText();
  await load();
  const view = await readSurface(page, { context, scope: 'main' });
  assert.equal(await result(), 'editing');
  assert.equal(await page.evaluate(() => document.activeElement === document.body), true);
  assert.doesNotMatch(JSON.stringify(view.review), /secret|Add row|Save/i);
  const task = view.review.find(item => item.kind === 'task');
  const box = await field.boundingBox();
  assert.deepEqual(task.signals.submitOrder, {
    count: 1, atPx: [[Math.round(box.x), Math.round(box.y)]],
  });
  assert.match(task.question, /Enter.*field/);
  await field.press('Enter');
  assert.equal(await result(), 'added');
  await load();
  await page.getByRole('button', { name: 'Save' }).click();
  assert.equal(await result(), 'saved');
  await load();
  await page.getByRole('button', { name: 'Add row' }).evaluate(button => { button.type = 'button'; });
  const clean = await readSurface(page, { context });
  assert.equal(clean.review.find(item => item.kind === 'task').signals.submitOrder, undefined);
  await field.press('Enter');
  assert.equal(await result(), 'saved');
});

test('distinguish submit order from a hidden default, an unrelated form and a single action', async () => {
  async function signals(buttons, field = '<input>') {
    await page.setContent(`<form id="other"></form><form>${field}${buttons}</form>`);
    const scope = await readSurface(page, { context });
    const data = scope.review.find(item => item.kind === 'task')?.signals;
    return [data?.submitOrder?.count || 0, data?.implicitSubmit?.count || 0];
  }
  const submit = '<input type="submit">';
  assert.deepEqual(await signals('<button hidden>Skip</button>' + submit), [0, 1]);
  assert.deepEqual(await signals('<button disabled>First</button>' + submit), [1, 0]);
  assert.deepEqual(await signals(submit + '<button hidden>Later</button><button>Send</button>'), [1, 0]);
  assert.deepEqual(await signals(submit + '<button type="submit">Second</button>', '<input type="email"><input type="number">'), [2, 0]);
  assert.deepEqual(await signals('<button>Only</button>'), [0, 0]);
  assert.deepEqual(await signals('<button form="other">Separate</button>' + submit), [0, 0]);
  assert.deepEqual(await signals('<button type="reset">Reset</button><button type="button">Preview</button>' + submit), [0, 0]);
  assert.deepEqual(await signals(submit + '<fieldset disabled><button>Later</button></fieldset>'), [0, 0]);
  assert.deepEqual(await signals(submit + submit, '<input readonly><input disabled><input type="checkbox"><textarea></textarea>'), [0, 0]);
});

test('an inert submitter only competes when Enter can activate it by default', async () => {
  const active = '<button id="save">Apply</button>';
  const inert = '<div inert><button id="alt">Another</button></div>';
  for (const first of [true, false]) {
    await page.setContent(`<form onsubmit="event.preventDefault(); this.nextElementSibling.textContent=event.submitter.id">
      <input id="entry">${first ? inert + active : active + inert}
    </form><output>idle</output>`);
    const box = await page.locator('#alt').boundingBox();
    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    assert.equal(await page.locator('output').innerText(), 'idle');
    await page.locator('#entry').press('Enter');
    assert.equal(await page.locator('output').innerText(), first ? 'alt' : 'save');
    const view = await readSurface(page, { context });
    const signals = view.review.find(item => item.kind === 'task').signals;
    assert.equal(signals.submitOrder?.count || 0, first ? 1 : 0);
  }
});

test('use the browser default when a select owns a button before the real action', async () => {
  await page.setContent(`<form onsubmit="event.preventDefault(); this.nextElementSibling.textContent=event.submitter.id">
    <select><button>Pick</button><option>Small</option></select>
    <input id="entry"><button type="submit" id="commit">Apply</button>
  </form><output>idle</output>`);
  const view = await readSurface(page, { context });
  const signals = view.review.find(item => item.kind === 'task').signals;
  assert.equal(signals.implicitSubmit, undefined);
  assert.equal(signals.submitOrder, undefined);
  await page.locator('#entry').press('Enter');
  assert.equal(await page.locator('output').innerText(), 'commit');
});

test('a later select picker opens the list without adding a form action', async () => {
  for (const type of ['', 'type="submit"']) {
    await page.setContent(`<style>
      select, select::picker(select) { appearance: base-select }
      select > button { display: flex; padding: 5px }
    </style>
      <form onsubmit="event.preventDefault(); this.nextElementSibling.textContent=event.submitter.id">
        <input id="entry"><button id="commit">Apply</button>
        <select><button ${type}><selectedcontent></selectedcontent></button><option>Small</option><option>Large</option></select>
      </form><output>idle</output>`);
    const readCount = async () => {
      const { review } = await readSurface(page, { context });
      return review.find(item => item.kind === 'task').signals.submitOrder?.count || 0;
    };
    const picker = await page.locator('select > button').boundingBox();
    assert.ok(picker?.width && picker.height);
    await page.mouse.click(picker.x + picker.width / 2, picker.y + picker.height / 2);
    assert.equal(await page.locator('select').evaluate(select => select.matches(':open')), true);
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('output').innerText(), 'idle');
    await page.locator('#entry').press('Enter');
    assert.equal(await page.locator('output').innerText(), 'commit');
    assert.equal(await readCount(), 0);
    await page.locator('select').evaluate(select => select.insertAdjacentHTML('afterend', '<button>Preview</button>'));
    assert.equal(await readCount(), 1);
  }
});

test('two intended submitters can share a form and Enter can select the right one', async () => {
  await page.setContent(`<form onsubmit="event.preventDefault(); this.nextElementSibling.textContent=event.submitter.value">
    <input><button type="submit" value="preview">Preview</button><button type="submit" value="publish">Publish</button>
  </form><output>idle</output>`);
  const view = await readSurface(page, { context });
  const task = view.review.find(item => item.kind === 'task');
  assert.equal(task.signals.submitOrder.count, 1);
  assert.doesNotMatch(task.question, /wrong|error|invalid/i);
  await page.locator('input').press('Enter');
  assert.equal(await page.locator('output').innerText(), 'preview');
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

import { sweepWidths } from '../skills/ui-delivery/assets/playwright/matrix.mjs';
import { observeUi } from '../skills/ui-delivery/assets/playwright/evidence.mjs';

test('equal endpoints surround two changes in visible branch identity, wrapping keeps the choice', async () => {
  const original = page.viewportSize();
  const readBranches = async (page, context) => {
    const labels = await page.getByRole('button').allInnerTexts();
    assert.equal(labels.length, 2);
    const view = await readSurface(page, { context });
    const competing = view.review.some(q => q.kind === 'competing-controls');
    assert.equal(competing, labels[0] === labels[1]);
    return competing ? 'same' : 'distinct';
  };
  for (const display of ['none', 'block']) {
    await page.setContent(`<style>@media (min-width: 387px) and (max-width: 392px) {
      button span { display: ${display} }
    }</style><button>Branch <span>11 King Street</span></button>
    <button>Branch <span>18 King Street</span></button>`);
    const result = await sweepWidths(page, { context, widths: [410, 370], read: readBranches });
    assert.deepEqual(result.unmeasured, []);
    assert.deepEqual(result.samples.filter(s => [370, 390, 410].includes(s.width)), [
      { width: 370, value: 'distinct' }, { width: 390, value: display === 'none' ? 'same' : 'distinct' },
      { width: 410, value: 'distinct' },
    ]);
    assert.deepEqual(result.boundaries.map(({ left, right }) => [left.width, right.width]),
      display === 'none' ? [[386, 387], [392, 393]] : []);
    assert.deepEqual(page.viewportSize(), original);
  }
});

test('unreadable widths and a limited budget leave the change unresolved', async () => {
  const original = page.viewportSize();
  const options = { context, widths: [380, 400], read: async page => {
    const width = await page.evaluate(() => innerWidth);
    if (width === 390) throw new Error('missing view');
    return width < 390 ? 'one' : 'two';
  } };
  await assert.rejects(sweepWidths(page, { ...options, budget: 2 }), /intermediate/);
  const result = await sweepWidths(page, { ...options, budget: 3 });
  assert.deepEqual(result.unmeasured, [{ width: 390, reason: 'missing view' }]);
  assert.deepEqual(result.gaps, [{ from: 381, to: 399 }]);
  assert.deepEqual(result.boundaries, [
    { left: { width: 380, value: 'one' }, right: { width: 400, value: 'two' } },
  ]);
  assert.deepEqual(page.viewportSize(), original);
});

test('keyboard dismissal distinguishes return, wrong record and a valid successor after deletion', async () => {
  const targets = { north: '[data-row=north] button', south: '[data-row=south] button', panel: '#close' };
  const focused = async targets => {
    const view = await observeUi(page, { context, targets });
    return Object.keys(view.targets).filter(key => view.targets[key].focused);
  };
  for (const mode of ['return', 'wrong', 'delete']) {
    await page.goto('about:blank');
    await page.setContent(`<div data-row="north">North<button>Open</button></div>
      <div data-row="south">South<button>Open</button></div>
      <section hidden><button id="close">Close</button></section>
      <script>
        const panel = document.querySelector('section');
        const rows = document.querySelectorAll('[data-row] button');
        rows[0].onclick = () => {
          panel.hidden = false;
          panel.querySelector('button').focus();
        };
        panel.onkeydown = event => {
          if (event.key !== 'Escape') return;
          panel.hidden = true;
          if ('${mode}' === 'delete') rows[0].parentElement.remove();
          rows['${mode}' === 'return' ? 0 : 1].focus();
        };
      </script>`);
    await page.keyboard.press('Tab');
    assert.deepEqual(await focused(targets), ['north']);
    await page.keyboard.press('Enter');
    assert.deepEqual(await focused(targets), ['panel']);
    await page.keyboard.press('Escape');
    const remaining = mode === 'delete' ? { south: targets.south, panel: targets.panel } : targets;
    const actual = await focused(remaining);
    assert.equal(await page.locator(targets.panel).isHidden(), true);
    assert.equal(await page.locator(targets.north).count(), mode === 'delete' ? 0 : 1);
    assert.deepEqual(actual, [mode === 'return' ? 'north' : 'south']);
    const expected = mode === 'delete' ? 'south' : 'north';
    assert.equal(actual[0] === expected, mode !== 'wrong');
  }
});
