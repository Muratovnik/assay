import { test } from 'node:test';
import assert from 'node:assert/strict';
import { evidenceContext, scanAccessibility, triageFindings } from '../../assets/playwright/evidence.mjs';

const context = { build: 'abc', scenario: 'edit', state: 'error-open', data: 'synthetic' };
const finding = { kind: 'violation', rule: 'button-name', target: ['#save'] };
const waiver = { rule: 'button-name', target: ['#save'], scenario: 'edit', state: 'error-open',
  reason: 'Fixture deliberately demonstrates a broken control', expires: '2026-10-01' };
const report = (findings = [finding]) => ({ context, findings });
test('evidence requires build, scenario, state and dataset identity', () => {
  assert.deepEqual(evidenceContext(context), context);
  for (const key of Object.keys(context)) assert.throws(() => evidenceContext({ ...context, [key]: '' }), TypeError);
});
test('deduplicate the same rule/target but keep a different element', () => {
  const result = triageFindings(report([finding, finding, { ...finding, target: ['#delete'] }]), [], '2026-09-12');
  assert.equal(result.active.length, 2);
});
test('waivers cannot cross scenario, state, rule, target or expiry', () => {
  assert.equal(triageFindings(report(), [waiver], '2026-09-12').waived.length, 1);
  for (const patch of [{ scenario: 'other' }, { state: 'closed' }, { rule: 'image-alt' },
    { target: ['#other'] }, { expires: '2026-09-11' }]) {
    const result = triageFindings(report(), [{ ...waiver, ...patch }], '2026-09-12');
    assert.equal(result.active.length, 1); assert.equal(result.unusedWaivers.length, 1);
  }
});
test('missing reasons, broad scopes and invalid dates are refused', () => {
  for (const patch of [{ reason: '' }, { rule: '*' }, { target: ['*'] }, { target: [] },
    { expires: 'never' }, { expires: '2026-02-30' }]) {
    assert.throws(() => triageFindings(report(), [{ ...waiver, ...patch }], '2026-09-12'), TypeError);
  }
});
test('incomplete results never become clean through a waiver', () => {
  const result = triageFindings(report([{ ...finding, kind: 'needs-review' }]), [waiver], '2026-09-12');
  assert.equal(result.needsReview.length, 1); assert.equal(result.waived.length, 0);
});
test('unknown finding kinds and invalid observation dates fail closed', () => {
  assert.throws(() => triageFindings(report([{ ...finding, kind: 'clean' }])), TypeError);
  assert.throws(() => triageFindings(report(), [], '2026-02-30'), TypeError);
});
const page = { locator: () => ({ count: async () => 1, isVisible: async () => true }) };
const base = { context, scope: '#editor', rules: ['button-name'] };
test('adapter binds scope and rules; preserves incompletes and omits HTML', async () => {
  const calls = [];
  const builder = { include: (scope) => { calls.push(scope); return builder; },
    withRules: (rules) => { calls.push(rules); return builder; }, analyze: async () => ({
      testEngine: { name: 'stub' }, timestamp: 'synthetic',
      violations: [{ id: 'button-name', nodes: [{ target: ['#save'], html: 'SECRET' }] }],
      incomplete: [{ id: 'color-contrast', nodes: [{ target: ['#caption'] }] }],
    }) };
  const result = await scanAccessibility(page, { ...base, createBuilder: () => builder });
  assert.deepEqual(calls, ['#editor', ['button-name']]);
  assert.deepEqual(result.findings.map((f) => f.kind), ['violation', 'needs-review']);
  assert.equal(JSON.stringify(result).includes('SECRET'), false);
});
test('adapter propagates analyzer failure; invisible or missing scope is not a pass', async () => {
  const builder = { include: () => builder, withRules: () => builder,
    analyze: async () => { throw new Error('engine failed'); } };
  await assert.rejects(scanAccessibility(page, { ...base, createBuilder: () => builder }), /engine failed/);
  const invisible = { locator: () => ({ count: async () => 1, isVisible: async () => false }) };
  await assert.rejects(scanAccessibility(invisible, { ...base, createBuilder: () => builder }), /visible container/);
  await assert.rejects(scanAccessibility(page, { ...base, rules: [], createBuilder: () => builder }), /rule IDs/);
});
import { readFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { checkEditReturn, checkVisibleEffect } from '../../assets/playwright/evidence.mjs';
import { sweepMatrix } from '../../assets/playwright/matrix.mjs';

const fixture = await readFile(new URL('./delayed-effect-fixture.html', import.meta.url), 'utf8');
const effectText = 'Cache write 35.3m';
const controlText = 'Long control description';
const active = '#subject:hover';
const ready = '#subject[data-resolved]';
const selector = '.effect';
const launch = { ignoreDefaultArgs: ['--hide-scrollbars'] };

test('edit outcome depends on both the source and the first value on return', async (t) => {
  const executablePath = process.env.UI_TEST_CHROMIUM;
  const browser = await chromium.launch({ ...launch, ...(executablePath ? { executablePath } : {}) });
  t.after(() => browser.close());
  const page = await browser.newPage();
  const editor = page.getByRole('dialog', { name: 'Edit label' });
  const box = editor.getByRole('textbox');
  const controls = {
    context, editor,
    readSource: () => page.locator('output').innerText(),
    open: () => page.getByText('Edit', { exact: true }).click(),
    readDraft: () => box.inputValue(),
    change: () => box.fill('private edit'),
    leave: async () => {
      await page.keyboard.press('Escape');
      await editor.waitFor({ state: 'hidden' });
    },
    expect: 'discard',
  };
  async function check(overrides = {}) {
    await page.setContent(`<output>private original</output>
      <button onclick="document.querySelector('dialog').showModal()">Edit</button>
      <dialog aria-label="Edit label"><input value="private original">
        <button onclick="this.parentNode.querySelector('input').value = document.querySelector('output').textContent; this.parentNode.close()">Discard</button>
        <button onclick="document.querySelector('output').textContent = this.parentNode.querySelector('input').value; this.parentNode.close()">Save</button>
      </dialog>`);
    const report = await checkEditReturn(page, { ...controls, ...overrides });
    assert.doesNotMatch(JSON.stringify(report), /private/);
    return report;
  }
  const exit = name => () => editor.getByRole('button', { name }).click();
  const lost = await check();
  assert.equal(lost.status, 'refuted');
  assert.deepEqual(lost.evidence, { source: 'original', reopened: 'edited' });
  assert.equal(lost.findings.length, 1);
  assert.equal((await check({ leave: exit('Discard') })).status, 'verified');
  assert.equal((await check({ expect: 'resume' })).status, 'verified');
  assert.equal((await check({ expect: 'commit', leave: exit('Save') })).status, 'verified');
  assert.equal((await check({ expect: 'commit' })).status, 'refuted');
  assert.equal((await check({ leave: exit('Save') })).status, 'refuted');
  for (const gap of [{ change: () => {} }, { leave: () => {} }, { readSource: () => null },
    { open: () => {} }, { readDraft: () => false }, { readSource: () => 'different' }]) {
    const report = await check(gap);
    assert.equal(report.status, 'unverified');
    assert.equal(report.findings.length, 0);
    assert.equal(report.inconclusive.length, 1);
  }
  const blocked = await check({ open: (page, step) => step === 'initial' && controls.open() });
  assert.equal(blocked.status, 'unverified');
  const empty = await check({ change: () => box.fill(''), leave: exit('Discard') });
  assert.equal(empty.status, 'verified');
  await assert.rejects(check({ expect: 'ignore' }), TypeError);
  await assert.rejects(check({ change: undefined }), TypeError);
});

async function loadEffect(page, variant, delay) {
  await page.mouse.move(0, 0);
  await page.setContent(fixture.replace('<script>', `<script>window.variant = ${JSON.stringify(variant)}; window.delay = ${delay};`));
}

const trigger = (page) => page.locator('#subject').hover({ timeout: 500 });
const trial = { trigger, active, ready };
const control = (variant, delay) => ({
  trigger, active, text: controlText, reset: (page) => loadEffect(page, variant, delay),
});
const options = { context, selector, text: effectText, trial, timeoutMs: 1250 };

test('delayed visible effects distinguish a blind role count from controlled rendered-text evidence', async (t) => {
  const executablePath = process.env.UI_TEST_CHROMIUM;
  const browser = await chromium.launch({ ...launch, ...(executablePath ? { executablePath } : {}) });
  const page = await browser.newPage();
  t.after(() => browser.close());
  t.diagnostic(`Browser ${browser.version()}`);

  const delay = 500;
  const controls = [
    { variant: 'delayed', effect: true, expected: 'refuted' },
    { variant: 'sr', effect: false, expected: 'observed' },
    { variant: 'short', effect: false, expected: 'observed' },
  ];
  await loadEffect(page, 'sr', delay);
  await trigger(page);
  await page.locator(ready).waitFor();
  assert.equal(await page.getByRole('tooltip').count(), 1);
  assert.deepEqual(await page.locator(selector).evaluate((element) => {
    const { width, height } = element.getBoundingClientRect();
    return [width, height];
  }), [1, 1]);

  const comparison = [];
  for (let pair = 0; pair < 3; pair++) {
    for (const { variant, effect, expected } of controls) {
      const row = { variant, pair, effect };
      const methods = pair === 1 ? ['candidate', 'baseline'] : ['baseline', 'candidate'];
      for (const method of methods) {
        await loadEffect(page, variant, delay);
        const started = performance.now();
        if (method === 'baseline') {
          await trigger(page);
          row.baseline = (await page.getByRole('tooltip').count()) === 0;
        } else {
          const result = await checkVisibleEffect(page, { ...options, expect: 'absent', control: control('control', delay) });
          assert.equal(result.status, expected, JSON.stringify(result));
          if (!effect) assert.equal(result.evidence.control.outcome, 'seen');
          row.candidate = result.status === 'observed';
        }
        row[`${method}Ms`] = Math.round(performance.now() - started);
      }
      comparison.push(row);
    }
  }
  assert.equal(comparison.length, 9);
  assert.equal(comparison.filter((row) => row.baseline === row.effect).length, 3);
  assert.equal(comparison.filter((row) => row.candidate === row.effect).length, 0);
  t.diagnostic(`Paired absence checks (ms) ${JSON.stringify(comparison)}`);
  await page.close();
});

test('visible effect requires the expected phrase, an active trial and decisive evidence', async (t) => {
  const executablePath = process.env.UI_TEST_CHROMIUM;
  const browser = await chromium.launch({ ...launch, ...(executablePath ? { executablePath } : {}) });
  const page = await browser.newPage();
  t.after(() => browser.close());
  const run = async (variant, overrides = {}) => {
    await loadEffect(page, variant, 25);
    return checkVisibleEffect(page, { ...options, expect: 'present', timeoutMs: 550, ...overrides });
  };
  assert.equal((await run('delayed', { trial: { trigger, active } })).status, 'observed');
  assert.equal((await run('transient', { trial: { trigger, active } })).status, 'observed');
  await page.locator(selector).waitFor({ state: 'detached' });
  assert.equal((await run('transient', { trial: { trigger, active: '#subject:not(:hover)' } })).status, 'unverified');
  assert.equal((await run('interrupted', { expect: 'absent', control: control('control', 25) })).status, 'unverified');
  const unsupportedRefutation = await run('wrong');
  assert.equal(unsupportedRefutation.status, 'unverified');
  assert.equal(unsupportedRefutation.evidence.trial.outcome, 'ready');
  assert.deepEqual(unsupportedRefutation.findings, []);
  const brokenControl = await run('wrong', { control: control('wrong', 25) });
  assert.equal(brokenControl.status, 'unverified');
  for (const mode of ['wrong', 'sr', 'clipped', 'offscreen', 'transparent', 'transparent-text']) {
    const result = await run(mode, { control: control('control', 25) });
    assert.equal(result.status, 'refuted', `${mode} ${JSON.stringify(result)}`);
  }
  assert.equal((await run('masked')).status, 'unverified');
  assert.equal((await run('short', { expect: 'absent' })).status, 'unverified');
  assert.equal((await run('short', { expect: 'absent', control: control('wrong', 25) })).status, 'unverified');
  assert.equal((await run('short', { expect: 'absent', trial: { trigger, active }, control: control('control', 25) })).status, 'unverified');
  const late = await run('no-ready', { expect: 'absent', control: control('control', 25) });
  assert.equal(late.status, 'refuted');
});

test('visible effect reads rendered composition before making a conclusion of absence', async (t) => {
  const executablePath = process.env.UI_TEST_CHROMIUM;
  const browser = await chromium.launch({ ...launch, ...(executablePath ? { executablePath } : {}) });
  const page = await browser.newPage();
  t.after(() => browser.close());

  for (const variant of ['hidden-infix', 'line-break', 'contents', 'boxless', 'transformed-text']) {
    await t.test(variant, async () => {
      await loadEffect(page, variant, 25);
      const transformed = variant === 'transformed-text';
      const result = await checkVisibleEffect(page, {
        ...options,
        expect: 'absent',
        text: transformed ? effectText.toUpperCase() : effectText,
        control: control('control', 25),
      });
      if (transformed) {
        assert.equal(result.status, 'unverified', JSON.stringify(result));
      } else {
        assert.equal(result.status, 'refuted', JSON.stringify(result));
      }
    });
  }
});

test('sweepMatrix merges refutations and unverified effects without passing the sweep', async (t) => {
  const executablePath = process.env.UI_TEST_CHROMIUM;
  const browser = await chromium.launch({ ...launch, ...(executablePath ? { executablePath } : {}) });
  const page = await browser.newPage();
  t.after(() => browser.close());
  const matrix = {
    widths: [390], launch, data: { path: 'delayed-effect-fixture.html' }, measure: ['no-effect'],
    states: [{ name: 'delayed', enter: [], measure: ['no-effect'] },
      { name: 'interrupted', enter: [], measure: ['no-effect'] }],
  };
  const report = await sweepMatrix(page, {
    context,
    matrix,
    load: ({ state }) => loadEffect(page, state === 'default' ? 'short' : state, 75),
    measurements: {
      'no-effect': (page, context) =>
        checkVisibleEffect(page, { ...options, context, expect: 'absent', control: control('control', 25) }),
    },
  });
  assert.equal(report.pass, false);
  assert.deepEqual(report.unmeasured, []);
  assert.deepEqual(report.findings.map(({ width, state, measurement, onlyInState }) =>
    [width, state, measurement, onlyInState]), [[390, 'delayed', 'no-effect', true]]);
  assert.deepEqual(report.inconclusive.map(({ width, state, measurement }) =>
    [width, state, measurement]), [[390, 'interrupted', 'no-effect']]);
});
