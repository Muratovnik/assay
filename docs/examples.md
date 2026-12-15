# Can a reader open the instructions?

Assay checks that a skill links to its supporting files. What happens if
you add a single `!` before a Markdown link? The original validator still
found the file, but a reader could no longer click through to the instructions.

Try any of the following tasks in a clone of
[Assay](https://github.com/Muratovnik/assay) that contains the
[original revision](https://github.com/Muratovnik/assay/commit/46e8a014f2351d1a30610afe467e06aa3a10452c)
and the [fix](https://github.com/Muratovnik/assay/commit/c8fc2ac19f61602d4a5f155bf3335df966c21d8b).
Each prompt names its inputs. You can inspect the same evidence on GitHub
without changing your checkout.

## Find the missing test

> Use test-audit on ReachabilityTests in tools/test_skill_resources.py at
> 46e8a01. How could a change to the link for references/core.md make the
> procedure inaccessible while the tests still pass? Give the smallest
> failing case. Then compare it with the test added in c8fc2ac.

In the [original tests](https://github.com/Muratovnik/assay/blob/46e8a014f2351d1a30610afe467e06aa3a10452c/tools/test_skill_resources.py),
the complete skill has a clickable link. Change `[core](references/core.md)`
to `![core](references/core.md)`. The file still exists. The new test
expects the validator to report `first/references/core.md` as unreachable.

To reproduce the failure, use a disposable clone with the
[tooling dependencies](../requirements-tools.txt) installed. Run these
commands from the repository root in Bash or PowerShell. The restore
commands affect only the test file in this clone.

```sh
git switch --detach 46e8a01
git restore --source=c8fc2ac -- tools/test_skill_resources.py
python -B -m unittest tools.test_skill_resources.ReachabilityTests.test_complete_skill_passes_when_skill_md_links_every_file
git restore -- tools/test_skill_resources.py
git switch --detach c8fc2ac
python -B -m unittest tools.test_skill_resources.ReachabilityTests.test_complete_skill_passes_when_skill_md_links_every_file
```

Running the regression test against both revisions gave these results.
The original validator returned an empty list and failed the assertion.
The fixed validator reported the missing link and passed the test.

## Review the fix against the requirement

> Use independent-audit to review c8fc2ac against “Writing a skill” in
> AGENTS.md at 46e8a01. Trace a link to a procedure, an image pointing
> to that procedure, and an embedded PNG through unreachable_problems.
> Cite the decision that controls each case and report any mismatch.

The [authoring rule](https://github.com/Muratovnik/assay/blob/46e8a014f2351d1a30610afe467e06aa3a10452c/AGENTS.md)
requires direct access from `SKILL.md`. In the
[changed validator](https://github.com/Muratovnik/assay/blob/c8fc2ac19f61602d4a5f155bf3335df966c21d8b/tools/skill_resources.py),
look for the `links_only=True` filter. Check its effect on all three cases.

| Entry in SKILL.md | Expected result |
| --- | --- |
| `[core](references/core.md)` | The reader can open the procedure. |
| `![core](references/core.md)` | Report the procedure as unreachable. |
| `![diagram](examples/diagram.png)` | Accept the embedded diagram. |

## Plan a change from primary sources

> Use research-driven-change to plan a fix for unreachable_problems at
> 46e8a01. Compare the project's authoring rule with CommonMark sections
> on links and images. Identify where to change the decision and give
> acceptance cases for both procedures and diagrams. Stop at the plan.

Compare the HTML in CommonMark's [links](https://spec.commonmark.org/0.31.2/#links)
and [images](https://spec.commonmark.org/0.31.2/#images) sections. One produces
an anchor, the other an image. The project decides which counts as access
to a procedure. Trace where the [original validator](https://github.com/Muratovnik/assay/blob/46e8a014f2351d1a30610afe467e06aa3a10452c/tools/skill_resources.py)
loses that distinction. A useful plan preserves image targets for diagrams
and requires a navigable link for Markdown procedures. Compare the proposed
cases with the table above before opening the fix.
