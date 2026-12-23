import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { launchBrowser } from '../skills/ui-delivery/assets/playwright/launch.mjs';

// The first line is Playwright's own; the rest of its message is a banner about `playwright install`.
const missing = path => new Error(`browserType.launch: Executable doesn't exist at ${path}\n╔═══╗\n║ npx playwright install ║\n╚═══╝`);
const refusing = error => ({ launch: async () => { throw error; } });

function cacheWith(t, ...builds) {
  const cache = mkdtempSync(join(tmpdir(), 'browser-cache-'));
  t.after(() => rmSync(cache, { recursive: true, force: true }));
  const path = build => join(cache, build, 'shell-win64', 'shell.exe');
  for (const build of builds) {
    mkdirSync(join(cache, build, 'shell-win64'), { recursive: true });
    writeFileSync(path(build), '');
  }
  return { cache, path };
}

test('a present build is launched once with the options as given', async () => {
  const calls = [];
  const browser = {};
  const options = { ignoreDefaultArgs: ['--hide-scrollbars'] };
  assert.equal(await launchBrowser({ launch: async given => { calls.push(given); return browser; } }, options), browser);
  assert.deepEqual(calls, [options]);
});

test('a missing build names what is expected and what is present, and launches nothing else', async t => {
  const { cache, path } = cacheWith(t, 'chromium_headless_shell-1255', 'chromium-1259', 'firefox-1259');
  // An interrupted download leaves the directory without the program.
  mkdirSync(join(cache, 'chromium_headless_shell-1257'));
  let launches = 0;
  const type = { launch: async () => { launches += 1; throw missing(path('chromium_headless_shell-1259')); } };
  await assert.rejects(launchBrowser(type), error => {
    assert.equal(error.expected, path('chromium_headless_shell-1259'));
    assert.deepEqual(error.present, [path('chromium_headless_shell-1255')]);
    assert.ok(error.message.includes('chromium_headless_shell 1259'));
    assert.ok(error.message.includes(error.present[0]));
    return true;
  });
  assert.equal(launches, 1);
});

test('an absent cache reports no build instead of hiding the launch error', async t => {
  const { cache } = cacheWith(t);
  await assert.rejects(launchBrowser(refusing(missing(join(cache, 'none', 'chromium-1', 'x', 'chrome')))),
    error => error.present.length === 0 && /No other build/.test(error.message));
});

test('any other launch failure passes through unchanged', async () => {
  const crash = new Error('browserType.launch: Target page, context or browser has been closed');
  await assert.rejects(launchBrowser(refusing(crash)), error => error === crash);
});
