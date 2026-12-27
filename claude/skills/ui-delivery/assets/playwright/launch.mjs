/** Launches the browser build this Playwright expects. When that build is missing, the error names it
 * and the builds that are present. It never picks one of them: the caller would compare results from a
 * browser nobody chose. A normal launch costs nothing extra; only the failure reads the cache directory.
 */
import { existsSync, readdirSync } from 'node:fs';

const MISSING = /Executable doesn't exist at (.+)/;
// <cache>/<browser>-<revision>/<path inside the build>
const BUILD = /^(.*)([\\/])([^\\/]+)-(\d+)([\\/].+)$/;

function presentBuilds(cache, separator, browser, inside) {
  let names = [];
  try { names = readdirSync(cache); } catch { /* No cache directory: no build is present. */ }
  return names.filter(name => name.startsWith(`${browser}-`) && /^\d+$/.test(name.slice(browser.length + 1)))
    .map(name => cache + separator + name + inside).filter(path => existsSync(path));
}

/** `browserType.launch(options)`. A missing build throws with `expected` (its path) and `present` (paths). */
export async function launchBrowser(browserType, options) {
  try {
    return await browserType.launch(options);
  } catch (error) {
    const expected = MISSING.exec(error?.message)?.[1].trim();
    if (!expected) throw error;
    const [, cache, separator, browser, revision, inside] = BUILD.exec(expected) ?? [];
    const present = browser ? presentBuilds(cache, separator, browser, inside) : [];
    throw Object.assign(new Error([
      `This Playwright expects ${browser ? `${browser} ${revision}` : 'a browser'}, which is not installed: ${expected}`,
      present.length ? `Present builds: ${present.join(', ')}` : 'No other build of it is present there.',
      "Install the expected build with this project's own Playwright, or pass a present one as executablePath and "
        + 'name its revision in the result: this Playwright was not released with it.',
    ].join('\n'), { cause: error }), { expected, present });
  }
}
