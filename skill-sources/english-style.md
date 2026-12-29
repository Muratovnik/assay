# Checking English prose with Slop Sans

Use this check on the English a reader will see. Check a post separately
from its title or thread when the writer will send them separately. Keep
code, markup, quotations and other languages out of the sample where
possible. Their presence can change the result. To reproduce a reported
signal, use the exact original input first.

## Run locally

Use Python 3.11+ with the dependency in `scripts/requirements-slop-sans.txt`
in an isolated environment. From this skill's directory, point to a local
copy of the [Slop Sans font](https://slopsans.context.dev/SlopSans.ttf) and
a UTF-8 file. Use `-` for standard input.

```sh
python -B scripts/slop_sans.py draft.txt --font SlopSans.ttf
```

If downloads are allowed, `--fetch-font` replaces `--font SlopSans.ttf`.
It downloads only the font into memory. Neither mode uploads text. With
permission to fetch dependencies, an isolated one-off run with uv is also
possible.

```sh
uv run --no-project --with-requirements scripts/requirements-slop-sans.txt python -B scripts/slop_sans.py draft.txt --fetch-font
```

Use the local file for repeated runs. The checker verifies the exact font
before use. If a dependency, the matching font or permission is missing,
continue the editorial review and distinguish it from a completed check.
Do not install packages globally or send the draft to a service.

## Read the result

- `phrases` locates contextual underlines across the whole input, one line
  at a time. Lines and character positions start at one and include both
  ends. The checker compares the glyphs HarfBuzz produces with the font's
  contextual alternates (`calt`) off and on.
- `editor` follows the [editor](https://slopsans.context.dev/) on the first
  160 whitespace-separated words. It needs at least 45 words before cleanup
  and 40 afterwards. It normalizes digits, apostrophes, punctuation and
  spaces, then measures how much the font's `ss03` feature changes the
  width at 2048 units. A difference of 1292 or more gives `strong`.
  A zero difference, insufficient text or over 8000 normalized characters
  gives `unavailable`. The difference is not a probability.
- `extra_window_count` counts additional 160-word samples. Assay advances
  80 words at a time and ends with the last 160 words. `extra_windows`
  lists only strong or unavailable samples, with inclusive word ranges.
  These overlapping samples give more chances for a false alarm.

Exit 1 asks you to review a phrase or a strong passage. Exit 0 means no
such flag in the checks that ran. A short post can have phrase coverage
alone. Exit 2 means the check failed. Inspect the error before retrying.

A passage can trigger either signal alone. Look for an actual cost to the
reader, such as a paragraph of process language hiding the one check they
need to perform. A familiar transition can be exactly right. Follow the
requested editing scope and keep facts, conditions and the author's voice.
After a revision, compare the affected passage in the same form. Stop
when the writing works. The [evaluation](https://slopsans.context.dev/benchmarks/)
shows both misses and false alarms.
