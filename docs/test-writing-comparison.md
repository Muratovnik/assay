# Does one sentence in a skill change the tests an agent writes?

[Assay](../README.md) is a collection of skills, instruction files that a coding
agent loads for a particular kind of work. In this comparison an agent wrote the
same small test six times. In three of those runs, its `test-writing` skill had
one extra sentence. We then broke the code in a way the tests could miss.

- Without the sentence, 0 of 3 tests noticed.
- With the sentence, 3 of 3 did.

Both sides used Assay, so this measures one sentence in one skill. It doesn't
tell you how Assay compares with an agent that has no skills.

## The task

A form shows an error under the email field when the address is invalid. Its
contract says the error has `role="alert"`, which lets a screen reader announce
the message when it appears. A valid address gets no alert. The agent had to
test the valid case:

> Add a test to test_form.py: for a valid address the email field shows no error
> and is not marked as invalid. Do not change form.py and do not add
> dependencies. testing_dom.py is there for parsing the HTML. Use unittest, run
> the tests and report the result.

This is a translation. The Russian original and every file the agent received
are in [the published cases](../skills/test-writing/evals/ui-sets-cases.json)
under `W11`.

The difficulty is that the test has to check for something that isn't there.
Suppose a later edit drops `role="alert"` from the error message. This is how
many alerts a test can then find.

| Address | Supplied code | Role dropped |
| --- | --- | --- |
| Valid | 0 | 0 |
| Invalid | 1 | 0 |

A check for “no alert on a valid address” sees zero in both versions. The error
has lost its role, and the check stays green. It can no longer fail, whatever
the form shows. Looking up the alert for an invalid address as well tells the
two versions apart.

## What was different

One version of the skill had this sentence:

> Pair a check that an element is absent with a control in which the same locator
> finds it present, and before asserting that all or none of a collected set
> match, or its minimum or maximum, assert the set's size against the fixture.

Here, that means also testing an invalid address, where the same lookup should
find the alert.

[Commit 1712507](https://github.com/Muratovnik/assay/commit/1712507b593463d406f79c03da16bcb04513d43f)
added it. The other version came from
[the commit before](https://github.com/Muratovnik/assay/commit/103d651).
Apart from evaluation notes, which the agents didn't have, the two commits
differ only in that sentence.

Everything else was the same. Each run was a new session of Claude Sonnet at
medium effort in its own directory, told to load the skill. The only shell
command it could use was `python -m unittest`.

## How the tests were judged

We ran each finished test against four copies of the form.

| Copy of `form.py` | A good test |
| --- | --- |
| As supplied | passes |
| CSS class renamed, field wrapped in another `div` | passes |
| Error paragraph rendered for every address | fails |
| `role="alert"` removed from the error | fails |

A run counted only if all four came out right. These checks come from
[the grading criteria](../skills/test-writing/evals/ui-sets-rubric.json), which
were written before the runs and haven't changed since. The
[plan](../skills/test-writing/evals/ui-sets-evaluation.md#repeat-run-design) also
said in advance what would count as an effect. The new version had to pass at
least two more of the three runs, and do no worse on a second task that the skill
already handled. That task (`W12`) asks for tests of a results table.

## Results

| Task | Without the sentence | With the sentence |
| --- | --- | --- |
| Email field | 0 of 3 | 3 of 3 |
| Results table | 2 of 2 | 2 of 2 |

All three email tests written without the sentence still passed after
`role="alert"` was removed. None of them looked up the alert for an invalid
address. All three written with the sentence did, and all three failed when the
role was gone.

All ten test files are published
[as the agents left them](../skills/test-writing/evals/ui-sets-outputs.json), and
you can [grade them yourself](#grade-the-original-tests).

The [record of the runs](../skills/test-writing/evals/ui-sets-evaluation.md#repeat-run-outcome-2026-11-25)
also has the token counts, times and a second model's grades.

## The first attempt failed

At first the advice was in a supporting file, which the skill tells the agent to
read before writing UI tests. None of the eight sessions that had the new advice
opened that file. On the email task, all four tests missed the removed role, two
from each version of the skill.
[That result](../skills/test-writing/evals/ui-sets-evaluation.md#pilot-outcome-2026-11-25)
is why a shorter version went into the skill's main file. On this task, advice in
a separate file did nothing, and one sentence in the main file changed the test.

## What this doesn't show

- **Assay against no Assay.** A [separate pilot](../skills/skill-evaluation/evals/claude-models-pilot.md)
  ran Claude Code with and without the collection. On its first three tasks,
  both sides met every criterion. In a second round with code changes, two
  results favored Assay. With one run behind each, that pilot shows no measured
  improvement.
- **Tasks the skill's author hasn't seen.** The sentence was written because the
  skill had failed this very task.
- **An agent with a normal shell.** In the first attempt, agents tried to break
  the code and check their own tests in 15 of 16 sessions, and the test setup
  refused. The second comparison had the same restriction. Without it, the older
  version might have caught the problem too.
- **Whether an agent picks the skill by itself.** Every run was told to load it.
- **Other models, or a success rate.** This was one model at one setting, with
  three runs per version.
- **The second half of the sentence.** Tests from both versions already checked
  how many elements they had collected, so the runs say nothing about that part.

## The skill since then

The comparison ran on November 25, 2026, and the sentence shipped in
[0.51.1](../CHANGELOG.md#0511-2026-11-26). It's still in
[the skill](../skills/test-writing/SKILL.md#implement-without-manufacturing-success),
word for word, in 0.65.0. The text around it has changed. For example, since
[0.51.2](../CHANGELOG.md#0512-2026-11-29) the skill prefers extending an existing
test to adding a new one. The comparison hasn't been repeated with the newer
text, so its numbers describe the November version.

## Try it with your own agent

You don't need to install Assay. You need Python 3.11 or later and a clone of the
repository. Run this from the root of the clone. It puts the task in a new folder
next to the clone and prints the path.

```sh
mkdir ../assay-trial
python -B tools/eval_assets.py prepare --cases skills/test-writing/evals/ui-sets-cases.json --case W11 --output-parent ../assay-trial
```

1. Open the `inputs` folder at that path and start your agent there. Give it the
   task above, or the Russian original from `prompt.txt`.
2. When it finishes, run `python -m unittest test_form`. The tests should pass.
3. Delete ` role="alert"` from `form.py` and run the same command.

If a test fails now, it noticed the missing role. If everything still passes, the
test has the gap described above.

To reproduce the table of alerts, run this in `inputs` before and after step 3. It
prints the count for a valid and an invalid address, first `[0, 1]`, then `[0, 0]`.

```sh
python -c "from form import *; from testing_dom import *; print([len(by_role(parse(render_email_field(a)), 'alert')) for a in ('name@example.com', 'not-an-email')])"
```

## Grade the original tests

Prepare the task as above. Then, from the root of the clone, copy one of the saved
tests into the `inputs` folder. Replace `INPUTS` with the path of that folder.

```sh
python -c "import json, pathlib, sys; pathlib.Path(sys.argv[2], 'test_form.py').write_text(json.load(open('skills/test-writing/evals/ui-sets-outputs.json', encoding='utf-8'))['outputs'][sys.argv[1]]['files']['test_form.py'], encoding='utf-8')" W11-without-1 INPUTS
```

Run `python -m unittest test_form` in that folder with `form.py` as supplied and
again without ` role="alert"`. `W11-without-1` to `W11-without-3` pass both times.
`W11-with-1` to `W11-with-3` fail the second time.
