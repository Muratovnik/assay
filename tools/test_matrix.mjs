import assert from 'node:assert/strict';
import test from 'node:test';
import { runInNewContext } from 'node:vm';
import { scanAccessibility } from '../skills/ui-delivery/assets/playwright/evidence.mjs';
import { reviewSurface } from '../skills/ui-delivery/assets/playwright/layout.mjs';
import { comparePaths } from '../skills/ui-delivery/assets/playwright/journey.mjs';
import { enterState, parseMatrix, settle, sweepMatrix, sweepStates } from '../skills/ui-delivery/assets/playwright/matrix.mjs';

// Stub only the browser boundary. The harness must interpret the actual settle result
// and the product callbacks, including callbacks that fail to return a report.
const page = (settled = true) => ({ setViewportSize() {}, evaluate: async () => settled });
const context = { build: 'test', scenario: 'orders', data: 'fixture', state: 'default' };
const matrix = {
  launch: { ignoreDefaultArgs: ['--hide-scrollbars'] },
  widths: [390], data: { path: 'orders.json' }, measure: ['title'],
};
const load = async () => {};
const clean = () => ({ findings: [] });

test('one product rule distinguishes a regression from an allowed change on replay', async () => {
  const cases = [
    // Losing the response must not create another copy on retry.
    ['retry', 1, 1, (lost, broken) => {
      const orders = new Set();
      const send = () => orders.add(broken ? orders.size : 'draft');
      send();
      if (lost) send();
      return orders.size;
    }],
    // Resolve a permanent link after the gallery has changed order.
    ['link', 'lake', 'lake', (reverse, broken) => {
      const photos = reverse ? ['snow', 'lake'] : ['lake', 'snow'];
      return broken ? photos[0] : photos.find(id => id === 'lake');
    }],
    // A shared filter legitimately changes both totals. Only one goes stale.
    ['filter', 5, 3, (filtered, broken) => {
      const prices = filtered && !broken ? [3] : [3, 2];
      return prices.reduce((a, b) => a + b);
    }],
    ['limit', true, false, (edge, broken) => {
      const amount = edge ? 100 : 99;
      return broken ? amount <= 100 : amount < 100;
    }],
    ['inclusive', true, true, (edge, broken) => {
      const amount = edge ? 100 : 99;
      return broken ? amount < 100 : amount <= 100;
    }],
  ];
  for (const [scenario, initial, after, run] of cases) {
    for (const broken of [false, true]) {
      const report = await comparePaths({}, {
        context: { ...context, scenario }, setup: p => { p.variant = false; return 'fresh'; },
        condition: p => p.variant, vary: p => { p.variant = true; },
        act: p => { p.result = run(p.variant, broken); }, observe: p => ({ result: p.result }),
        expected: { result: initial }, changed: { result: after },
      });
      assert.equal(report.pass, !broken, scenario);
      assert.deepEqual(report.findings.map(q => q.path), broken ? ['variant'] : [], scenario);
    }
  }
});

test('a second run needs the same starting state and a real intervention', async () => {
  const trial = options => comparePaths({ key: 'customer-secret', order: 0 }, {
    context, setup: page => page.key, condition: page => page.order, vary: page => page.order++,
    act: page => { page.selected = page.order === 0; },
    observe: page => ({ selected: page.selected }),
    expected: { selected: true }, changed: { selected: false }, ...options,
  });
  assert.equal((await trial()).pass, true); // A change can legitimately clear the selection.
  await assert.rejects(trial({ expected: {}, changed: {} }), /nonempty/);
  for (const [options, step] of [
    [{ setup: page => page.key += 'x' }, 'setup'],
    [{ vary: () => {} }, 'intervention'],
    [{ act: () => { throw new Error('customer-secret'); } }, 'action'],
  ]) {
    const report = await trial(options);
    assert.equal(report.pass, false);
    assert.deepEqual(report.findings, []);
    assert.equal(report.inconclusive[0].step, step);
    assert.doesNotMatch(JSON.stringify(report), /customer-secret/);
  }
  const unseen = await trial({ observe: () => ({}) });
  assert.deepEqual(unseen.inconclusive.map(entry => entry.field), ['selected', 'selected']);
  assert.equal(unseen.pass, false);
});

test('a surface review keeps the whole task, each pair and doubts raised outside the scan', async () => {
  const pair = { kind: 'competing-controls', question: 'Which record?', atPx: [[0, 0], [30, 0]] };
  const view = { context, review: [pair], omitted: 0 };
  const answer = { decision: 'explained', cue: 'row heading', predicted: 'second', observed: 'second',
    comparison: 'The other row changed only the first record' };
  const assess = (reply, concerns) => sweepStates(page(), { context, load,
    measure: () => reviewSurface(view, q => q.kind === 'task' ? answer : reply, concerns) });
  for (const reply of [undefined, { note: 'probably fine' }, { ...answer, decision: 'deferred' },
    { ...answer, decision: 'ambiguous' }, { ...answer, comparison: ' ' }, { ...answer, observed: null },
    { ...answer, cue: '' }, { ...answer, predicted: undefined }]) {
    const report = await assess(reply);
    assert.equal(report.pass, false);
    assert.deepEqual(report.inconclusive[0].atPx, pair.atPx);
  }
  const concern = { question: 'Which draft returned?' };
  const unresolved = reviewSurface(view, q => q === concern ? undefined : answer, [concern]);
  assert.equal(unresolved.pass, false);
  assert.equal(unresolved.inconclusive[0].question, concern.question);
  const wrong = await assess({ ...answer, observed: 'both' });
  assert.equal(wrong.pass, false);
  assert.equal(wrong.findings[0].kind, pair.kind);
  assert.equal((await assess({ decision: 'defect', evidence: 'both records changed' })).findings.length, 1);
  assert.equal((await assess(answer)).pass, true);
});

test('no detected options still needs a first reading, and missing coverage stays visible', () => {
  const view = { context, review: [], omitted: 0 };
  const report = reviewSurface(view);
  assert.equal(report.pass, false);
  assert.equal(report.inconclusive[0].kind, 'task');
  const limited = reviewSurface({ ...view, omitted: 2, review: [{ kind: 'task', question: 'Which?' }] });
  assert.deepEqual(limited.inconclusive.map(q => q.kind), ['task', 'omitted']);
  assert.throws(() => reviewSurface({ context }), /surface/i);
});

// Keep the expected outcome independent of the list of states the product actually walks.
const table = { width: 390, state: 'default', measurement: 'rows',
  fields: ['filled', 'available'], accept: ({ filled, available }) => Math.abs(filled - available) <= 1 };
const sweepRows = (rows, extra = {}) => sweepMatrix(page(), { context, load,
  matrix: { ...matrix, measure: ['rows'] }, measurements: { rows }, required: [table], ...extra });

test('a successful neighboring assertion cannot substitute for the requested observation', async () => {
  const missing = await sweepRows(() => ({ findings: [], readings: { sortable: true } }));
  assert.equal(missing.pass, false);
  assert.match(missing.unmeasured[0].reason, /rows.*filled/);
  const fault = await sweepRows(() => ({ findings: [], readings: { filled: 92, available: 460 } }));
  assert.equal(fault.pass, false);
  assert.equal(fault.findings[0].measurement, 'rows');
  assert.deepEqual(fault.findings[0].values, { filled: 92, available: 460 });
  const control = await sweepRows(() => ({ findings: [], readings: { filled: 459.5, available: 460, extra: 99 } }));
  assert.equal(control.pass, true);
  assert.deepEqual(control.checks, [{ width: 390, state: 'default', measurement: 'rows',
    values: { filled: 459.5, available: 460 }, pass: true }]);
});

test('a dropped width, state or measurement is refused before a browser action', async () => {
  let visits = 0;
  for (const mismatch of [{ state: 'drawer' }, { width: 900 }, { measurement: 'expanded' }]) {
    await assert.rejects(sweepRows(clean, { required: [{ ...table, ...mismatch }], load: () => { visits++; } }),
      /missing required measurement/);
  }
  assert.equal(visits, 0);
});

test('required comparisons need unique cells, input fields and an explicit verdict', async () => {
  for (const required of [[], [table, table], [{...table, fields: []}], [{...table, accept: null}]]) {
    await assert.rejects(sweepRows(clean, { required }), TypeError);
  }
  for (const readings of [undefined, {}, Object.create({ filled: 390, available: 390 }),
    ...[null, '', NaN, Infinity, [], {}].map(filled => ({ filled, available: 1 }))]) {
    const report = await sweepRows(() => ({ findings: [], readings }));
    assert.equal(report.pass, false);
    assert.equal(report.unmeasured.length, 1);
    assert.deepEqual(report.checks, []);
  }
  const sample = () => ({ findings: [], readings: { filled: 0, available: 0 } });
  const zero = await sweepRows(sample);
  assert.equal(zero.pass, true);
  const missing = await sweepRows(sample, { required: [{ ...table, accept: () => undefined }] });
  assert.equal(missing.pass, false);
  assert.equal(missing.unmeasured.length, 1);
});

test('each check uses its own width and state, preserves a failed baseline and handles a missing reading', async () => {
  const grid = { ...matrix, widths: [390, 900], measure: ['rows'], states: [{ name: 'drawer', enter: [] }] };
  const required = grid.widths.flatMap(width => ['default', 'drawer'].map(state => ({ ...table, width, state })));
  const result = await sweepRows((_, { width, state }) => {
    if (width === 390 && state === 'default') return { findings: [{ kind: 'control-missing' }] };
    return { findings: [], readings: { filled: state === 'drawer' ? 100 : 400, available: 400 } };
  }, { matrix: grid, required });
  assert.equal(result.pass, false);
  assert.equal(result.checks.length, 3);
  assert.equal(result.unmeasured.length, 1);
  assert.deepEqual(result.findings.map(({ width, state, onlyInState }) => [width, state, onlyInState]),
    [[390, 'default', false], [390, 'drawer', false], [900, 'drawer', true]]);
});

test('a different default assertion cannot prove an issue unique to the open state', async () => {
  const grid = { ...matrix, measure: ['rows'], states: [{ name: 'drawer', enter: [] }] };
  const drawer = { ...table, state: 'drawer', accept: ({ filled }) => filled > 1 };
  const sample = () => ({ findings: [], readings: { filled: 1, available: 1 } });
  for (const required of [[drawer], [table, drawer]]) {
    const result = await sweepRows(sample, { matrix: grid, required });
    assert.equal(result.pass, false);
    assert.equal(result.findings[0].onlyInState, false);
  }
});

test('inconclusive input stays open even with matching values, and a bad comparison cannot hide other findings', async () => {
  const pending = await sweepRows(() => ({ inconclusive: [{ reason: 'loading' }], readings: { filled: 0, available: 0 } }));
  assert.equal(pending.pass, false);
  assert.deepEqual(pending.checks, []);
  const broken = await sweepRows(() => ({ findings: [{ kind: 'cut' }], readings: { filled: 1, available: 1 } }),
    { required: [{ ...table, accept: async () => { throw new Error('font missing'); } }] });
  assert.equal(broken.pass, false);
  assert.equal(broken.findings[0].kind, 'cut');
  assert.match(broken.unmeasured[0].reason, /font missing/);
});

test('holes in matrix arrays cannot silently erase a required state or width', () => {
  for (const change of [{ widths: Array(1) }, { states: Array(1) }, { measure: Array(1) },
    { states: [{ name: 'open', enter: [], widths: Array(1) }] }]) {
    assert.throws(() => parseMatrix({ ...matrix, ...change }), TypeError);
  }
});

test('a panel that closes while settling leaves its cell unmeasured, even after a successful wait', async () => {
  const measured = [];
  let visible = false;
  const browser = {
    ...page(),
    locator(selector) {
      assert.equal(selector, '#panel');
      return { waitFor: async () => { visible = true; }, isVisible: async () => visible };
    },
    evaluate: async () => { visible = false; return true; },
  };
  const panel = { name: 'open', enter: [{ action: 'wait', selector: '#panel' }], visible: '#panel' };
  const report = await sweepMatrix(browser, {
    context, load, matrix: { ...matrix, states: [panel, { name: 'next', enter: [] }] },
    measurements: { title: (_, cell) => { measured.push(cell.state); return clean(); } },
  });
  assert.equal(report.pass, false);
  assert.deepEqual(measured, ['default', 'next']);
  assert.equal(report.unmeasured.length, 1);
  assert.match(report.unmeasured[0].reason, /#panel/);
  const stable = await sweepStates({ ...browser, ...page() }, { context, states: [panel], load, measure: clean });
  assert.equal(stable.pass, true);
  for (const invalid of ['', ' ', null, false, []]) {
    assert.throws(() => parseMatrix({ ...matrix, states: [{ ...panel, visible: invalid }] }), /visible/);
  }
});

test('the host bounds settlement even if the page delivers no frames or timers', async () => {
  const stalled = { evaluate: () => new Promise(() => {}) };
  let guard;
  try {
    const late = new Promise((resolve) => { guard = setTimeout(resolve, 2000, 'still waiting'); });
    assert.equal(await Promise.race([settle(stalled), late]), false);
  } finally {
    clearTimeout(guard);
  }
  assert.equal(await settle(page()), true);
});

test('the page observation rechecks animations and scroll through the final frames', async () => {
  // Run the real page function in an isolated frame schedule. Deliver ten frames
  // before the deadline, without a wall-clock dependency or global browser mocks.
  const observe = (mode, start) => {
    let frame = 0;
    const panel = { scrollLeft: 0, scrollTop: 0 };
    const document = {
      getAnimations: () => mode === 'animation' && frame >= start ? [{ playState: 'running' }] : [],
      querySelectorAll: () => [panel],
    };
    return settle({ evaluate: (fn, limit) => runInNewContext(`(${fn})(limit)`, {
      document, limit, scrollX: 0, scrollY: 0,
      setTimeout: (callback) => setImmediate(callback), clearTimeout: clearImmediate,
      requestAnimationFrame(callback) {
        if (frame < 10) queueMicrotask(() => {
          frame++;
          if (mode === 'scroll' && frame >= start) panel.scrollTop++;
          callback();
        });
      },
    }) });
  };
  assert.equal(await observe('idle', 0), true);
  assert.equal(await observe('animation', 2), false);
  assert.equal(await observe('animation', 5), false);
  assert.equal(await observe('scroll', 5), false);
});

test('an open state needs a conclusive default before a finding can be state-specific', async () => {
  const states = [{ name: 'open', enter: [] }];
  const found = { findings: [{ kind: 'cut', targets: ['title'] }] };
  for (const [baseline, expected] of [
    [undefined, false], [{ inconclusive: [{ reason: 'loading' }] }, false], [found, false], [clean(), true],
  ]) {
    const report = await sweepStates(page(), { context, states, load,
      measure: (_, cell) => cell.state === 'default' ? baseline : found });
    const open = report.findings.filter((entry) => entry.state === 'open');
    assert.equal(open.length, 1);
    assert.equal(open[0].onlyInState, expected);
  }
});

test('a failed default load supplies no baseline for the next state', async () => {
  const report = await sweepMatrix(page(), { context,
    matrix: { ...matrix, states: [{ name: 'open', enter: [] }] },
    load: ({ state }) => { if (state === 'default') throw new Error('cannot load'); },
    measurements: { title: () => ({ findings: [{ kind: 'cut' }] }) },
  });
  assert.equal(report.unmeasured[0].state, 'default');
  assert.equal(report.findings.length, 1);
  assert.equal(report.findings[0].onlyInState, false);
});

test('onlyInState compares the same conclusive measurement at the same width', async () => {
  const measure = ['failed', 'pending', 'unchanged', 'changed'];
  const report = await sweepMatrix(page(), {
    context, load, matrix: { ...matrix, measure, widths: [390, 1280],
      states: [{ name: 'open', enter: [], measure: [...measure, 'extra'] }] },
    measurements: Object.fromEntries([...measure, 'extra'].map((name) => [name, (_, cell) => {
      if (cell.state === 'default') {
        if (name === 'failed') throw new Error('missing data');
        if (name === 'pending') return { inconclusive: [{ reason: 'loading' }] };
        if (name === 'changed' && cell.width === 390) return clean();
      }
      return { findings: [{ kind: 'cut', targets: [name === 'changed' ? 'unchanged' : name] }] };
    }])),
  });
  const open = report.findings.filter((entry) => entry.state === 'open');
  assert.equal(open.length, 10);
  assert.deepEqual(open.filter((item) => item.onlyInState).map((item) => [item.width, item.measurement]),
    [[390, 'changed']]);
});

test('both sweeps compare rule and target from scanAccessibility reports', async () => {
  const states = [{ name: 'open', enter: [] }];
  const browser = { ...page(), locator: () => ({ count: async () => 1, isVisible: async () => true }) };
  const measure = (page, cell) => scanAccessibility(page, {
    context: cell, scope: '#editor', rules: ['button-name', 'color-contrast'],
    createBuilder: () => ({
      include() { return this; },
      withRules() { return this; },
      async analyze() {
        const open = cell.state === 'open';
        const save = { target: ['#frame', '#save'] };
        const retry = { target: ['#frame', '#retry'] };
        return { violations: [
          { id: 'button-name', impact: open ? 'serious' : 'critical', nodes: open ? [save, retry] : [save] },
          ...(open ? [{ id: 'color-contrast', nodes: [save] }] : []),
        ], incomplete: [] };
      },
    }),
  });
  const stateReport = await sweepStates(browser, { context, states, load, measure });
  const matrixReport = await sweepMatrix(browser, { context, load,
    matrix: { ...matrix, states, measure: ['a11y'] }, measurements: { a11y: measure } });
  for (const report of [stateReport, matrixReport]) {
    assert.equal(report.pass, false);
    assert.deepEqual(report.unmeasured, []);
    assert.deepEqual(report.findings.map(({ state, kind, rule, target, onlyInState }) =>
      [state, kind, rule, target, onlyInState]), [
      ['default', 'violation', 'button-name', ['#frame', '#save'], false],
      ['open', 'violation', 'button-name', ['#frame', '#save'], false],
      ['open', 'violation', 'button-name', ['#frame', '#retry'], true],
      ['open', 'violation', 'color-contrast', ['#frame', '#save'], true],
    ]);
  }
});

test('one row measurement distinguishes rows by their targets', async () => {
  const report = await sweepMatrix(page(), { context, load,
    matrix: { ...matrix, states: [{ name: 'open', enter: [] }], measure: ['row'] },
    measurements: { row: (_, { state }) => ({ findings: [
      { kind: 'row', targets: ['digestBox', 'digest'] },
      ...(state === 'open' ? [{ kind: 'row', targets: ['alertsBox', 'alerts'] }] : []),
    ] }) },
  });
  assert.deepEqual(report.unmeasured, []);
  assert.deepEqual(report.findings.map(({ state, measurement, targets, onlyInState }) =>
    [state, measurement, targets, onlyInState]), [
    ['default', 'row', ['digestBox', 'digest'], false],
    ['open', 'row', ['digestBox', 'digest'], false],
    ['open', 'row', ['alertsBox', 'alerts'], true],
  ]);
});

test('a missing or malformed report leaves a state unmeasured', async () => {
  for (const result of [undefined, null, {}, Object.create({ findings: [] }), { pass: false, delta: null }, { findings: null },
    { findings: [], inconclusive: 'pending' }, { findings: [], pass: false }]) {
    const report = await sweepStates(page(), { context, load, measure: async () => result });
    assert.equal(report.pass, false, JSON.stringify(result));
    assert.deepEqual(report.measured, []);
    assert.equal(report.unmeasured.length, 1);
    assert.equal(report.unmeasured[0].state, 'default');
    assert.match(report.unmeasured[0].reason, /measurement failed/);
  }
});

test('a report cannot hide an inherited observation behind its own clean result', async () => {
  let getterRead = false;
  const inherited = { get inconclusive() { getterRead = true; return [{ reason: 'loading' }]; } };
  for (const prototype of [inherited, { pass: true }, { findings: [] }]) {
    const result = Object.create(prototype);
    if (!Object.hasOwn(prototype, 'findings')) result.findings = [];
    else result.inconclusive = [{ reason: 'incomplete' }];
    const report = await sweepMatrix(page(), { context, matrix, load, measurements: { title: () => result } });
    assert.equal(report.pass, false);
    assert.equal(report.unmeasured.length, 1);
    assert.match(report.unmeasured[0].reason, /own property/);
  }
  assert.equal(getterRead, false);
});

test('a supplied pass flag is boolean, while ordinary reports can omit it', async () => {
  for (const pass of ['false', 0, null, undefined]) {
    const report = await sweepStates(page(), { context, load, measure: () => ({ findings: [], pass }) });
    assert.equal(report.pass, false);
    assert.match(report.unmeasured[0].reason, /pass.*boolean/);
  }
  for (const result of [{ findings: [] }, { findings: [], pass: true }, { get findings() { return []; } }]) {
    const report = await sweepStates(page(), { context, load, measure: () => result });
    assert.equal(report.pass, true);
  }
});

test('one missing callback result cannot hide inside a successful cell', async () => {
  const report = await sweepMatrix(page(), { context, load, matrix: { ...matrix, measure: ['title', 'row'] },
    measurements: { title: clean, row: async () => {} } });
  assert.equal(report.pass, false);
  assert.equal(report.cells[0].measured, false);
  assert.equal(report.unmeasured.length, 1);
  assert.match(report.unmeasured[0].reason, /row/);
});

test('a failed measurement retains earlier evidence and allows the remaining measurements', async () => {
  const result = await sweepMatrix(page(), {
    context, load, matrix: { ...matrix, measure: ['title', 'image', 'row'] },
    measurements: {
      title: () => ({ findings: [{ kind: 'cut', targets: ['name'] }] }),
      image: async () => { throw new Error('not loaded'); },
      row: () => ({ inconclusive: [{ reason: 'font unavailable' }] }),
    },
  });
  assert.equal(result.pass, false);
  assert.equal(result.unmeasured.length, 1);
  assert.equal(result.cells[0].measured, false);
  assert.equal(result.cells[0].findings, 1);
  assert.deepEqual(result.findings.map((item) => item.measurement), ['title']);
  assert.deepEqual(result.inconclusive, [
    { reason: 'font unavailable', measurement: 'row', state: 'default', width: 390 },
  ]);
  assert.match(result.unmeasured[0].reason, /image.*not loaded/);
});

test('a thrown value without a string representation does not discard other measurements', async () => {
  for (const error of [Object.create(null), { toString: 'not callable' }]) {
    const report = await sweepMatrix(page(), { context, load, matrix: { ...matrix, measure: ['row', 'title'] },
      measurements: {
        row: () => { throw error; },
        title: () => ({ findings: [{ kind: 'cut' }] }),
      },
    });
    assert.equal(report.pass, false);
    assert.match(report.unmeasured[0].reason, /row/);
    assert.deepEqual(report.findings.map((item) => item.measurement), ['title']);
  }
});

test('a finding without a serializable comparison key fails its own measurement', async () => {
  const cyclic = {};
  cyclic.self = cyclic;
  for (const finding of [{ targets: [1n] }, { targets: cyclic }, { rule: 1n }, { target: cyclic }]) {
    const report = await sweepMatrix(page(), { context, load, matrix: { ...matrix, measure: ['title', 'row'] },
      measurements: {
        title: () => ({ findings: [{ kind: 'cut' }] }),
        row: () => ({ findings: [finding] }),
      },
    });
    assert.equal(report.pass, false);
    assert.equal(report.unmeasured.length, 1);
    assert.match(report.unmeasured[0].reason, /row/);
    assert.deepEqual(report.findings.map((item) => item.measurement), ['title']);
  }
});

test('one finding alone prevents a pass in both sweeps', async () => {
  const measure = () => ({ findings: [{ kind: 'cut', targets: ['name'] }] });
  const states = await sweepStates(page(), { context, load, measure });
  const grid = await sweepMatrix(page(), { context, matrix, load, measurements: { title: measure } });
  for (const report of [states, grid]) {
    assert.deepEqual(report.unmeasured, []);
    assert.deepEqual(report.inconclusive, []);
    assert.deepEqual(report.findings.map((item) => item.kind), ['cut']);
    assert.equal(report.pass, false);
  }
});

test('an inconclusive measurement alone prevents a pass', async () => {
  const result = await sweepMatrix(page(), { context, load, matrix,
    measurements: { title: () => ({ findings: [], inconclusive: [{ reason: 'pending' }] }) } });
  assert.equal(result.pass, false);
  assert.deepEqual(result.findings, []);
  assert.deepEqual(result.unmeasured, []);
  assert.deepEqual(result.inconclusive, [
    { reason: 'pending', measurement: 'title', state: 'default', width: 390 },
  ]);
});

test('an unsettled page cannot qualify a cell or trigger its measurement', async () => {
  let observed = false;
  const result = await sweepMatrix(page(false), { context, matrix, load,
    measurements: { title: () => { observed = true; return clean(); } } });
  assert.equal(result.pass, false);
  assert.equal(observed, false);
  assert.match(result.unmeasured[0].reason, /settle/);
  await assert.rejects(enterState(page(false), { name: 'open', enter: [] }), /settle/);
});

test('prototype members do not register actions', () => {
  assert.throws(() => parseMatrix({ ...matrix, states: [{ name: 'open', enter: [{ action: 'constructor' }] }] }),
    /unknown state action/);
});

test('inherited measurement names fail preflight before any browser action', async () => {
  let resized = false;
  await assert.rejects(sweepMatrix({ ...page(), setViewportSize() { resized = true; } },
    { context, load, matrix: { ...matrix, measure: ['toString'] }, measurements: {} }),
    /no measurement function named toString/);
  assert.equal(resized, false);
});

test('explicit names work, including a state named __proto__ and a measurement named toString', async () => {
  const states = [{ name: '__proto__', enter: [] }];
  const sweep = await sweepStates(page(), { context, states, load, measure: clean });
  assert.equal(sweep.pass, true);
  assert.deepEqual(Object.keys(sweep.results), ['default', '__proto__']);
  assert.deepEqual(sweep.results.__proto__, { findings: [] });
  const result = await sweepMatrix(page(), {
    context, load, matrix: { ...matrix, states, measure: ['toString'] }, measurements: { toString: clean },
  });
  assert.equal(result.pass, true);
  assert.deepEqual(result.cells.map((cell) => cell.state), ['default', '__proto__']);
});
