# Changelog

Each release's entry is written by hand in the release commit, from the
[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) subjects
since the previous release, and checked with `relkit notes <version> --strict`.
Sections and entry format follow
[`conventional-changelog-angular`](https://github.com/conventional-changelog/conventional-changelog/tree/master/packages/conventional-changelog-angular);
every entry links to the commit that introduced it.

## [0.73.0](https://github.com/Muratovnik/assay/compare/v0.72.0...v0.73.0) (2026-12-30)

### Features

* **ui-delivery:** Test short interface text with 50 tasks in English and Russian. Can a reader tell whether an export includes the three checked shipments or all 62 matches? The new cases pair questions with separate grading criteria and include editable translation files. Six more prompts test when to select the skill. The skill’s instructions are unchanged. ([9759d15](https://github.com/Muratovnik/assay/commit/9759d1569e7175a062db2c8367ff48839536dfc2))

### Bug Fixes

* **checks:** Two routing tests now leave a fresh checkout clean. They used to leave an empty directory that stopped the integration check on Linux and Windows. ([6eb76df](https://github.com/Muratovnik/assay/commit/6eb76dfb4b942e008ee2de8b2326d49c16cfc9ce))

## [0.72.0](https://github.com/Muratovnik/assay/compare/v0.71.0...v0.72.0) (2026-12-29)

### Features

* **reviews:** Use `review-status` to find changed plans with missing reviews or unresolved questions. Set `ASSAY_REVIEW_EVENTS=1` to record local handoffs in Codex or Claude Code. The check matches the exact document sent for review. It cannot certify the review or block a chat response. ([81b985e](https://github.com/Muratovnik/assay/commit/81b985e662e84bf0cc6b3544a7110ddd725c035d))
* **reviews:** Projects that check conclusions before reuse can now flag decisions that depend on changed or unavailable sources and track corrections to earlier deliveries. ([88ef8e9](https://github.com/Muratovnik/assay/commit/88ef8e9a32371b16032e86bdc27c5aad16f895a1))
* **distribution-planning:** Compare a calendar with the requested placements using two CSV files. The checker reports missing or duplicate placements, changed dates and posts out of order within a feed. ([7267174](https://github.com/Muratovnik/assay/commit/72671745a6b14735fc180a16c839500c6e1bd6c4))
* **integration:** Maintainers can run checks from an accepted revision against a candidate commit. The runner detects changes to required checks before launch and compares native link sources and destinations with the accepted inventory. ([09386ba](https://github.com/Muratovnik/assay/commit/09386ba7b8bc0cb252df0e02d3ec6cb0a7a9ff99))

### Bug Fixes

* **integration:** Include the activation rule validator when checking for unapproved changes. Resolve the checkout path before comparing links so different spellings of the same directory agree. ([d22f536](https://github.com/Muratovnik/assay/commit/d22f536ef63da24867863aa03c056505cc723d33))
* **checks:** Preserve empty Git environment values when testing local reviews on Windows. Include the review setting when deciding whether to reuse release checks. ([9acee56](https://github.com/Muratovnik/assay/commit/9acee56b03b8b526ed863eee532de1e79f4034af))

## [0.71.0](https://github.com/Muratovnik/assay/compare/v0.70.0...v0.71.0) (2026-12-29)

### Features

* **writing:** Check English drafts locally with Slop Sans in `text-writing` and `technical-writing`. The optional checker locates phrases to review and flags passages in longer drafts. It needs the matching font and HarfBuzz binding. The text stays on your machine. ([7db37a1](https://github.com/Muratovnik/assay/commit/7db37a1e663a2b01e3bd6a93d13179e974c49c35))
* **codex:** When a web tool call and its result are both visible, Assay can flag a search listing or gaps in a page's numbered lines. The reminder helps you see which parts of a source still need checking. ([5e05ed1](https://github.com/Muratovnik/assay/commit/5e05ed1a478786b3d86e67858f7fcd8ba72c4120))

### Bug Fixes

* **codex:** Check optional agent profiles against the selected plugin revision during upgrades. Differences produce warnings by default. Use `--strict-profiles` to fail the check if an installed profile differs or cannot be verified. ([1c76e44](https://github.com/Muratovnik/assay/commit/1c76e4410ed07d7346454666d150d9b0a26cb897))
* **hooks:** Keep separate reminders for different kinds of edits in one Codex patch. A direct `git mv` also prompts a check that the moved file still receives the intended checks. ([d30257b](https://github.com/Muratovnik/assay/commit/d30257b5a7b07f72b4fb8a30a554e074b7e1954c))
* **reports:** Detect empty sections and unfinished verification tables in Claude Code and in the optional Codex report review. In Claude Code, wait for a successful result before treating a background stop request as complete. ([f12f31c](https://github.com/Muratovnik/assay/commit/f12f31cb610a11aa7c20b94815d121fb69ecd749))
* **route-subagents:** Treat early replies as provisional. Check the evidence before the first action that depends on a reply and revisit affected decisions when a correction arrives. ([8f8c281](https://github.com/Muratovnik/assay/commit/8f8c2814c7fac4522695974f4e844bcda9b5e87d))

## [0.70.0](https://github.com/Muratovnik/assay/compare/v0.69.0...v0.70.0) (2026-12-29)

### Features

* **content-strategy:** When choosing topics for a collection, look for readers' questions before grouping sources or reviewing proposed titles. If you already have a fixed list, stick to it. When you merge topics, keep track of each decision the reader needs to make. Check where the finished collection answers each question and flag what it leaves open. ([c8fc107](https://github.com/Muratovnik/assay/commit/c8fc10726f07999930aaa82c993d00b4334c1aca))
* **packaging:** The skills.sh index groups the six audience and outreach skills together and lists redirects for three renamed skills. Maintainers can build a local Copilot trial from a matching delivery commit. Each skill carries the resources it links to, even when they belong to another skill. ([c9eebd9](https://github.com/Muratovnik/assay/commit/c9eebd981d7c7e941a59965f83fbb2a499ef8aaf))

### Bug Fixes

* **audience-research:** Check whether the recipient can get the information directly before recommending a purchase. When comparing costs, count whole packs and any work the purchase leaves to do. ([9b8c1bc](https://github.com/Muratovnik/assay/commit/9b8c1bc711d0928f54e3d87c2db590b49e056508))
* **community-engagement:** Put required disclosures inside the reply the sender can copy. Keep private details in the message to the person authorized to act on them. ([9b8c1bc](https://github.com/Muratovnik/assay/commit/9b8c1bc711d0928f54e3d87c2db590b49e056508))
* **impact-analysis:** Test eligibility before ranking options. When two groups overlap, check whether the decision holds for both the smallest and largest possible combined audience. ([9b8c1bc](https://github.com/Muratovnik/assay/commit/9b8c1bc711d0928f54e3d87c2db590b49e056508))
* **product-adoption:** Compare a saved instruction with the original request, then check what the recipient saw, understood and did. A correct outcome can hide two mistakes that cancel each other out. ([9b8c1bc](https://github.com/Muratovnik/assay/commit/9b8c1bc711d0928f54e3d87c2db590b49e056508))

## [0.69.0](https://github.com/Muratovnik/assay/compare/v0.68.0...v0.69.0) (2026-12-28)

### Features

* **writing:** Trace where readers lose the thread of a sentence, keep an exception next to the action it limits, and give readers the answer they need before asking them to follow a story. A new research review in English and Russian examines what keeps people reading and what they remember. ([0248386](https://github.com/Muratovnik/assay/commit/02483864159019b9e0812ae353c9fb481364e979))

### Bug Fixes

* **route-subagents:** Include earlier decisions that could change a recommendation in the material sent for review, even when the draft omits them. ([dfab0d5](https://github.com/Muratovnik/assay/commit/dfab0d56e388aea45157dd617b3f544433649d13))
* **skills:** Check whether earlier project decisions still apply before recommending an action. Retrospectives now distinguish finding a decision, reading it and applying it to the original advice. ([666f732](https://github.com/Muratovnik/assay/commit/666f732538951f4c1dcfe3f8d1cac60a3f67fbf3))
* **ui-delivery:** Compare the last visible frame of an animated copy with the first visible frame of the real item. Check the destination and status separately when motion ends. A card can reach the right column and still jump as the copy disappears. ([ad81931](https://github.com/Muratovnik/assay/commit/ad81931be0b42219971b304a26dd557f15c07e86))

## [0.68.0](https://github.com/Muratovnik/assay/compare/v0.67.1...v0.68.0) (2026-12-28)

### Features

* **text-writing:** Choose among the author's examples by audience and purpose. The same writer may open a post by describing how things used to work and start a reply with a direct answer. Keep quoted questions and automatic signatures separate from the writer's own style. ([03efcb6](https://github.com/Muratovnik/assay/commit/03efcb65e941fd047dae0081dd1f0fb1f1886ce3))

### Bug Fixes

* **text-writing:** The Russian and Chinese grading criteria no longer reward copying an offer to reschedule from a sample email. The exercises in all three languages now check both the original and new meeting days. ([ac3a385](https://github.com/Muratovnik/assay/commit/ac3a3858e90366ead8bf9524b37bda0fc9c7ceb0))

### Documentation

* **research:** A new review in English and Russian shows how to distinguish what readers praise, what they understand and what they can do independently. ([957cd78](https://github.com/Muratovnik/assay/commit/957cd78ed3ea411774a0b1681c68c0a90b999f6e))

## [0.67.1](https://github.com/Muratovnik/assay/compare/v0.67.0...v0.67.1) (2026-12-28)

### Bug Fixes

* **audience-research:** Check whether the recipient can get the information directly before recommending a purchase. When comparing costs, distinguish the quantity needed for each job from the quantity the buyer must pay for. ([81feb9f](https://github.com/Muratovnik/assay/commit/81feb9fad24e5d750cc9360fccb7e624ca684b63))
* **community-engagement:** Keep required disclosures inside the message people will copy. Separate public and private replies, and distinguish what a moderator must do now from decisions reserved for someone else. ([81feb9f](https://github.com/Muratovnik/assay/commit/81feb9fad24e5d750cc9360fccb7e624ca684b63))
* **content-strategy:** For a single editorial priority, give the action and the reason. When correcting a material error, include a way to check copies already in use. ([bfa2f65](https://github.com/Muratovnik/assay/commit/bfa2f65a53aa7fbe15e839918753e07c067bb039))
* **distribution-planning:** Check permission to prepare, submit and publish separately. Compare feasible schedules against the actual deadlines, budget and audience overlap. ([30feb23](https://github.com/Muratovnik/assay/commit/30feb23a5bd99bbde13450cf0a9ab39ab07c6339))
* **impact-analysis:** Apply eligibility limits before rounding or ranking. Account for known groups when estimating a range, and check that the recommendation agrees with the figures throughout the answer. ([81feb9f](https://github.com/Muratovnik/assay/commit/81feb9fad24e5d750cc9360fccb7e624ca684b63))
* **product-adoption:** Trace a handoff from the original assignment through the saved record, what the recipient saw and their first unaided action. A correct result can hide two errors that cancel out. ([81feb9f](https://github.com/Muratovnik/assay/commit/81feb9fad24e5d750cc9360fccb7e624ca684b63))

## [0.67.0](https://github.com/Muratovnik/assay/compare/v0.66.0...v0.67.0) (2026-12-27)

### Features

* **skills:** Six new skills bring the collection to 23. Use `audience-research` to identify a need, `content-strategy` to choose what to publish and `distribution-planning` to check venues and timing. `community-engagement` helps with responses and contributions, `product-adoption` with trials and repeat use, and `impact-analysis` with interpreting outcomes. ([13b47b2](https://github.com/Muratovnik/assay/commit/13b47b2dbe2fdd68b5cbc4e67c0431ccecd643fa))
* **writing:** Set the goal of an article separately from any invitation to try a product. Check the venue’s rules before helping with a submission. In a guide, check that the reader can find the facts needed to follow it. ([9204c0f](https://github.com/Muratovnik/assay/commit/9204c0f2a0b0dfdedfa4641184046627dc7a94e9), [13b47b2](https://github.com/Muratovnik/assay/commit/13b47b2dbe2fdd68b5cbc4e67c0431ccecd643fa))
* **skill-evaluation:** When a new procedure also introduces facts, compare it with the existing method given the same facts to isolate the effect of the procedure. ([13b47b2](https://github.com/Muratovnik/assay/commit/13b47b2dbe2fdd68b5cbc4e67c0431ccecd643fa))
* **code-change, test-writing:** Guidance on Vue reactive state and on checking a result through its consumer now appears directly in the skills. ([c3e1daa](https://github.com/Muratovnik/assay/commit/c3e1daac31769413248ae57b9c67529b77a6b74e))
* **packaging:** The `agent-plugin` folder now includes a quick start, links to the bundled skills, support and a privacy policy pinned to the source commit. The Antigravity icon has transparent margins. ([8ba4115](https://github.com/Muratovnik/assay/commit/8ba4115ab6d9c01bf6df5a9f46a8cdf4553a48e2), [15e05e1](https://github.com/Muratovnik/assay/commit/15e05e19b9377259d1c29358eb97485b7a438af9))

### Bug Fixes

* **impact-analysis:** Count a successful retry after a failed export as one success. Evidence of a return requires a separate use by the same participant after that success. ([07e0c39](https://github.com/Muratovnik/assay/commit/07e0c39aa6347bbb8430e5b55e2010bfd1eec071), [13b47b2](https://github.com/Muratovnik/assay/commit/13b47b2dbe2fdd68b5cbc4e67c0431ccecd643fa))
* **hooks:** The research reminder distinguishes a comparison of candidate tools from a statement about what a team currently uses, in English and Russian. ([a602f8b](https://github.com/Muratovnik/assay/commit/a602f8bf89bc96dc7ba69ec6cd247dd2fa3ad5d1), [7631bb1](https://github.com/Muratovnik/assay/commit/7631bb1fc2b77acc3c73eaf0b1a9db1bdd3a810d))
* **route-subagents:** Close HTTP error responses and responses to redirects the routing evidence collector refuses. ([ef7b83b](https://github.com/Muratovnik/assay/commit/ef7b83b9d75a32e437e49d8dc19e740742a7d631))

## [0.66.0](https://github.com/Muratovnik/assay/compare/v0.65.0...v0.66.0) (2026-12-25)

### Features

* **retrospective:** Confirm a cause by tracing the lost fact or instruction from its first record to the point where it was lost, through every handoff and compaction. List every instruction the user gave and what became of it. Look for earlier decisions that deferred or rejected the same fix, and check whether their condition for returning has been met. ([ca8d442](https://github.com/Muratovnik/assay/commit/ca8d4429e2155caa190cab213135cdbd5121cb8e))
* **critical-discussion:** Before weighing a choice, look for an earlier decision on it by the name of each option. A search by the suspected symptom misses it. A decision found this way holds only while its own conditions do. ([3d1e1f3](https://github.com/Muratovnik/assay/commit/3d1e1f37a913f8f46d6bff2aea104e68fe4052df))
* **route-subagents:** Check a document of facts against its source before several workers get it. Each of them copies its errors, and its "there is no such thing" passes for a check. ([f5e0134](https://github.com/Muratovnik/assay/commit/f5e013419a2157138b29e34c61ea90ccec66e8c1))
* **route-subagents:** Say who repairs after a review. The worker that made the change takes the first repair. After a second failure, or a finding against the approach itself, a new worker gets the current changes marked as not accepted. ([e685631](https://github.com/Muratovnik/assay/commit/e685631767d19db620e1ee9ce7fbc4d1d1a4dda9))
* **evidence-reviewer:** A premise review now lists every factual mismatch it finds, apart from its three observations. ([fcdb1c5](https://github.com/Muratovnik/assay/commit/fcdb1c5d3573c39231081ab44b849a713a4e898f))
* **code-change:** Judge a check by its own exit code. `| tail`, `| grep` and `;` hide a failure behind the status of the last command. ([794cbb6](https://github.com/Muratovnik/assay/commit/794cbb6ad2217efb72a42ab74dd9ae6642077c5c))
* **code-change:** In a Russian reply, the lines about changed tests and an optional proposal have a Russian form. ([bc712bd](https://github.com/Muratovnik/assay/commit/bc712bdd4f552dfee966fb9d36183c753cd58e32))
* **test-writing:** When a repository, database or environment is slow to build for every test, build it once and give each test a copy. Fail the test that changes the original. ([af20d4d](https://github.com/Muratovnik/assay/commit/af20d4d826c7e8447bc8ce8298121956219093f0))
* **test-writing:** Keep the machine's own configuration out of the tools a fixture runs. A developer's global Git hooks cost time on every fixture commit and can refuse it. ([4810f6e](https://github.com/Muratovnik/assay/commit/4810f6e49ed5b30f855228bb5c979f7c82cfd58e))
* **ui-delivery:** A new Playwright helper, `launchBrowser`, names the expected browser build and the ones present when the expected build is missing. It never switches to another build by itself. ([4c1f755](https://github.com/Muratovnik/assay/commit/4c1f755e6c73dc2d62964a372c9af44b471b0488))
* **technical-writing:** The source section checker notes a link that a new section of the same name would move, and suggests a stable address when there is one. ([39e5eec](https://github.com/Muratovnik/assay/commit/39e5eec61e8aa4053ec84246a04a5ce701087690))
* **tools:** `check_codex_hooks.py --revision` compares the installed Codex package with a commit without running Git in the package. A Git command there can make Codex withdraw its trust from every hook. ([6776060](https://github.com/Muratovnik/assay/commit/677606030fbc4886e7839ba53a0035c17f55e952))
* **packaging:** `python -B tools/assay.py package --catalogs <new directory>` builds the packages for the plugin directories from the current commit and checks each one. ([6391408](https://github.com/Muratovnik/assay/commit/63914087f8617a3ce8058af1716c6f71ce395e56)) ([3a7e3c2](https://github.com/Muratovnik/assay/commit/3a7e3c2f03c4958b33a12a4ace86fb3c4973b01d))

### Bug Fixes

* **hooks:** The check on reading a file in full now holds only a claim that speaks of reading. A table that spells codes out in full no longer triggers it. ([5213808](https://github.com/Muratovnik/assay/commit/52138089dd54f5acb5705344f2a56765bec9e73c))
* **hooks:** The reminder to look for existing solutions no longer reacts to a sentence that names the place examined, such as "in this repository there is no .txt file". ([fd68cb9](https://github.com/Muratovnik/assay/commit/fd68cb9bfe11b64816536f0499a7a0705bb00a0b))
* **route-subagents:** A worker gets the absolute path of a skill that comes from outside Assay. The start hook used to send it to the Assay skills directory for every skill. ([d44f1be](https://github.com/Muratovnik/assay/commit/d44f1be54eb454777da2aac4dad635baad4a1f67))
* **route-subagents:** Every worker that may create files gets a scratch directory of its own. Two workers left to choose picked the same path, and the first to finish deleted the other's files. ([e06b44f](https://github.com/Muratovnik/assay/commit/e06b44f40e3a22c3a0c5ae8bae2c1ebd250e8580))
* **route-subagents:** A packet for a Claude Code worker no longer says how to wait for a long run. The start hook already says it, and the packet's own wording could contradict the hook. ([ea8d32c](https://github.com/Muratovnik/assay/commit/ea8d32c1d6f579ef3225d39b21415d41091f388f))
* **tools:** The Codex hook check keeps the answer when the app server exits slowly, and names the stage that failed. ([725aa3c](https://github.com/Muratovnik/assay/commit/725aa3c6325d718b6281610820e57b6f36e8af84))

## [0.65.0](https://github.com/Muratovnik/assay/compare/v0.64.0...v0.65.0) (2026-12-23)

### Features

* **code-change:** When a function, option or setting will be called by other code, look for the easiest wrong call that would still run, such as two swapped arguments or a zero read as "no limit". If that mistake would matter, make it impossible or make it fail at the call. ([80f6886](https://github.com/Muratovnik/assay/commit/80f6886a97df54c33ecd6f002c71a5786aa2d410))

### Bug Fixes

* **hooks:** The first page fetch or question to the owner is now held once when nothing in the session has opened the matching skill. It used to be held only after a failed attempt to open it. The retry always passes. ([da86a2b](https://github.com/Muratovnik/assay/commit/da86a2b1f83efa445b5dcb611f6b5982802cc2dd))
* **hooks:** A message from another session or a running agent is now recognized by its tag, so it gets the short reminder meant for such messages instead of the full skill check. ([8bb6482](https://github.com/Muratovnik/assay/commit/8bb6482e3c9a53c19261e633f1f648d6c8c9f175))
* **hooks:** An invalid routing configuration is reported with the key, limit or file that makes it invalid. ([88f9f27](https://github.com/Muratovnik/assay/commit/88f9f27c9d490adb706e97dd694ff03624d236ad))
* **ui-delivery:** The Figwright guidance limits how many text nodes one batch creates. After a timeout it says to read the tree first, because a blind repeat makes duplicates. ([b3996ec](https://github.com/Muratovnik/assay/commit/b3996ecbb3aab5c0de52d7b1be13125ab7b69819))
* **route-subagents:** Model guidance now covers Opus 5.6 and Sonnet 5.6 and reads the vendor's rebuilt page on thinking. ([3b5f6cc](https://github.com/Muratovnik/assay/commit/3b5f6cc379623f2144e3ace74a16faf39e53aad9))

## [0.64.0](https://github.com/Muratovnik/assay/compare/v0.63.2...v0.64.0) (2026-12-23)

### Features

* **ui-delivery:** Check what people see while they drag something. The dragged item should stay recognizable, its landing place should show before release, and cancelling should restore the previous order, size and saved value. A press without movement should change nothing. After the drop, check the reading position, focus and any draft. A splitter that moves its own edge needs no copy. ([7f84fe6](https://github.com/Muratovnik/assay/commit/7f84fe67fa206ed502c8a3d217dacd49a5cafeb9))

## [0.63.2](https://github.com/Muratovnik/assay/compare/v0.63.1...v0.63.2) (2026-12-22)

### Bug Fixes

* **implementation-planning:** A costly decision no longer needs a rollback plan, or a reason for leaving one out, when reverting the commit or reinstalling the previous version is enough. Migrated data, published contracts and settings outside version control still need one. The architecture skill follows the same rule. ([23a35c2](https://github.com/Muratovnik/assay/commit/23a35c2b45beb3694dc35641c4fdb1cbe91e93e8))
* **ui-delivery:** The Figwright guidance now describes version 0.8.1. It says to import variables and styles from a published library before binding them, and where to look when the plugin does not answer. ([ddd9df1](https://github.com/Muratovnik/assay/commit/ddd9df14f13a2670303e3ca65fd043b84d804f43))

## [0.63.1](https://github.com/Muratovnik/assay/compare/v0.63.0...v0.63.1) (2026-12-22)

### Bug Fixes

* **hooks:** Editing a test file now clears the repeated-run reminder in Codex even when a Linux host receives a Windows path. Relative and absolute paths to the same working directory now count toward the same reminder. ([f6ffcd2](https://github.com/Muratovnik/assay/commit/f6ffcd2ba3c2143f0e05cadead6c78e08fb3b25f))

## [0.63.0](https://github.com/Muratovnik/assay/compare/v0.62.2...v0.63.0) (2026-12-22)

### Features

* **ui-delivery:** Check that localized instructions lead to the right control and that users can tell what succeeded when a later step fails. A new Playwright example checks a button's visible label, accessible name and the record it opens separately. ([bd69f53](https://github.com/Muratovnik/assay/commit/bd69f5318db53b1501d2cc0f564e719b4961a133))

### Bug Fixes

* **technical-writing:** The source section checker now writes UTF-8 reports. A character outside the Windows code page could interrupt the check before it reported whether a link pointed to the right section. ([2e99064](https://github.com/Muratovnik/assay/commit/2e99064eee7ddd09a3d5ec80d6a338abdafdbe7a))

## [0.62.2](https://github.com/Muratovnik/assay/compare/v0.62.1...v0.62.2) (2026-12-21)

### Bug Fixes

* **ui-delivery:** Check what the field accepted before leaving the editor. The Playwright example now catches truncated input even when the editor correctly discards the draft. ([6dab98a](https://github.com/Muratovnik/assay/commit/6dab98a91ab308c2129326c626b9e080ad6c60a5))
* **ui-delivery:** Check the first visible response when input interrupts a transition. A panel can jump before reaching the right position, and a button can miss a press while appearing. ([6dab98a](https://github.com/Muratovnik/assay/commit/6dab98a91ab308c2129326c626b9e080ad6c60a5))

## [0.62.1](https://github.com/Muratovnik/assay/compare/v0.62.0...v0.62.1) (2026-12-21)

### Bug Fixes

* **skills:** When a report is replaced or a test run is excluded, trace each result it contained. Check which attempt supplied the result the recipient used. A delayed response from the first attempt can make a retry look successful. ([61d8275](https://github.com/Muratovnik/assay/commit/61d82756528f6a80808849f5710d4c95e6c87f60), [cc82457](https://github.com/Muratovnik/assay/commit/cc824573aeab79a63a5647fca9c50c3a7bc15f5d))
* **test-writing:** Determine the expected path independently of the behavior under test. A missing preview could otherwise cause the test to skip checking whether it appeared. ([dad1547](https://github.com/Muratovnik/assay/commit/dad1547c465324b72520e248cd371874c41817aa))
* **ui-delivery:** Keep the full record of each unresolved question when filtering browser review output. ([caf9575](https://github.com/Muratovnik/assay/commit/caf957514c6398720b2de44f6987c5fc2270da7f))
* **profiles:** Identify roles without local file access in their generated descriptions and specify what to include in the request. A path alone cannot supply review criteria to those roles. ([a643d56](https://github.com/Muratovnik/assay/commit/a643d569cda662375c006b859781e4493dc11c51), [fca525a](https://github.com/Muratovnik/assay/commit/fca525ab85c71cb2b45bf0258064cd190e030984))
* **skills:** Recover missing sections of long instructions and check access to the required inputs before delegating. Review changes from the original base, including edits to test selection and helpers made before a handoff. ([afda40c](https://github.com/Muratovnik/assay/commit/afda40cd2d55cd04a51a410d0ba051a33cd51f99))
* **hooks:** Clarify when Claude Code can retry a report that Assay held for correction. The retry relies on the same stored request key. ([0552c2b](https://github.com/Muratovnik/assay/commit/0552c2bcc0306fb842a3c2e9890d011da47cc884))

## [0.62.0](https://github.com/Muratovnik/assay/compare/v0.61.0...v0.62.0) (2026-12-20)

### Features

* **hooks:** Codex can point to the relevant guidance when a patch changes a UI test or splits a Vue component. One patch can raise several distinct notes. Codex also flags repeated commands and prompts for verification after a confirmed edit. ([a8a167c](https://github.com/Muratovnik/assay/commit/a8a167ccd6ad9914cf865bd63f951c17ec2e13e1), [a95c800](https://github.com/Muratovnik/assay/commit/a95c8002f06da539dde4a528baca196b37d870f5), [8e5b9ab](https://github.com/Muratovnik/assay/commit/8e5b9ab5aa28b01149e0d3f6b90e98ef015aa1af))
* **hooks:** Codex and Claude Code can remind you to explain changes to existing test lines. Inserting a new test alone does not trigger this note. ([0b769b9](https://github.com/Muratovnik/assay/commit/0b769b9960c98f17e629a6bd20bc6cb501a0171e), [5d01a8c](https://github.com/Muratovnik/assay/commit/5d01a8c62e03eca16821b036dfafb946f9a3fa9f), [9cb94d7](https://github.com/Muratovnik/assay/commit/9cb94d777ede8bee1e053b18ecc2555ff7dbc30e))
* **hooks:** Codex registers `SubagentStop`. The optional `codex_report_review` setting can request one continuation when a verification table has an unfinished row after a confirmed code edit. It defaults to `false`. Review plugin hook trust after upgrading. ([a95c800](https://github.com/Muratovnik/assay/commit/a95c8002f06da539dde4a528baca196b37d870f5), [9cb94d7](https://github.com/Muratovnik/assay/commit/9cb94d777ede8bee1e053b18ecc2555ff7dbc30e), [97693d4](https://github.com/Muratovnik/assay/commit/97693d4b881897012814098a4caa620564908af7))
* **hooks:** Recognize verification reports in English, Russian and Chinese. Count filled rows outside code examples. ([44554b2](https://github.com/Muratovnik/assay/commit/44554b24f679513ce0f687ce1dfc03b6b37b358d), [00f60bc](https://github.com/Muratovnik/assay/commit/00f60bce4c0284bd2add73d929eb07a72b2cccbb))

### Bug Fixes

* **hooks:** Check the current skill text in tool results. Keep evidence with the recipient and discard stale matches after a context reset or package change. A command that only names a path cannot confirm that its contents arrived. ([f1d7c6f](https://github.com/Muratovnik/assay/commit/f1d7c6f9e798c321835c10aa48cc5344a95cc726), [0ba75b0](https://github.com/Muratovnik/assay/commit/0ba75b0f455b2da3b0b4c68a5956ce6da246adad), [ef8347d](https://github.com/Muratovnik/assay/commit/ef8347d5107a108a18e57f62a6cc91295653224c), [651d06a](https://github.com/Muratovnik/assay/commit/651d06ad662622a7d2c83f90390aaec7d66c43f0), [f067541](https://github.com/Muratovnik/assay/commit/f0675418586c35115738c4a9f54f5b883c674fd1))
* **hooks:** Match edits and retries to their original calls. Ignore conflicting results, unfinished operations and apparent downloads that only quote a URL in a header or example. ([2cb7e21](https://github.com/Muratovnik/assay/commit/2cb7e214fab094baabd90716f6e14ac704ecabc5), [515609b](https://github.com/Muratovnik/assay/commit/515609bb18818ee56cc517f8a2d7937172a1aa54), [d405e29](https://github.com/Muratovnik/assay/commit/d405e29a91cc91ef3cf80c99d900202048cfe800), [84df0ad](https://github.com/Muratovnik/assay/commit/84df0ad2cfa50e4f1abbd1454aaf897b57392e61), [3c47f20](https://github.com/Muratovnik/assay/commit/3c47f204a50795652848eae54f9138195126236d))
* **hooks:** Keep unfinished checks across a coordinator message without applying an earlier completed handoff to a new task. Remind the parent to check the delivered version against the original request and revisit later corrections and caveats. ([9531621](https://github.com/Muratovnik/assay/commit/9531621f9ca7ede25f9a4f743466ee05393f291e), [f7a9718](https://github.com/Muratovnik/assay/commit/f7a9718287565a5e006dd0cf7f7b4fe02c4b4e0c))
* **hooks:** Follow the host's disclosure rules in the Codex skill reminder. Warn when inspecting a cached Git checkout can change the fingerprint Codex uses for trust. ([9b09f08](https://github.com/Muratovnik/assay/commit/9b09f087047f14030aafb6b3df3c9200518ae902), [a49b1af](https://github.com/Muratovnik/assay/commit/a49b1af7438817357c46227c011df94e762a72fb))
* **release:** Retry the final directory rename briefly when Windows holds a file open during backup or restore. If the destination appears during the wait, leave it untouched. ([c52200f](https://github.com/Muratovnik/assay/commit/c52200f107b682657fba6c28019fd42d5bf050f3))
* **skills:** Clarify where to run evaluation probes, which checks to report and how to inspect a handoff against its original requirements. ([9291cdb](https://github.com/Muratovnik/assay/commit/9291cdb902c159bba3ec42820db75bff866d6e90))

## [0.61.0](https://github.com/Muratovnik/assay/compare/v0.60.0...v0.61.0) (2026-12-19)

### Features

* **ui-delivery:** Compare two ways to finish an open-ended task using the same difficult data. Check which visual cues help people choose the right item. Record where a first attempt went wrong even when a retry succeeds. ([df582a8](https://github.com/Muratovnik/assay/commit/df582a88db1a6b3fa153537e700c08bf331db897))
* **skill-evaluation:** Start with the decision a skill should help someone make. Follow the result through handoff and corrections. Check whether an evaluation accepts a valid alternative, rejects a plausible shortcut and leaves missing evidence unresolved. The new `require_calibration` helper checks recorded control identities and verdicts. ([9f25bc4](https://github.com/Muratovnik/assay/commit/9f25bc43c6a0be52a43a8568b254df1231238d0d), [df582a8](https://github.com/Muratovnik/assay/commit/df582a88db1a6b3fa153537e700c08bf331db897))

## [0.60.0](https://github.com/Muratovnik/assay/compare/v0.59.3...v0.60.0) (2026-12-19)

### Features

* **hooks:** Ask Codex to explain what it will check and name the procedure and skill once in an existing progress update. Lead with the reason when explaining a decision, or put the names on a separate line in a long update. ([1a775c2](https://github.com/Muratovnik/assay/commit/1a775c2d43e9278200bea9a7150924c1208b5da1))

### Bug Fixes

* **research:** Check whether search filters exclude part of the original question. When reporting interim results, distinguish the current finding from what remains open. ([83d2ee1](https://github.com/Muratovnik/assay/commit/83d2ee18e585aa0ef2640d8e3da84de5a5e43884), [894209f](https://github.com/Muratovnik/assay/commit/894209f4b1f785f86398a485f5c45743dd74b4a5))
* **evidence-research:** Distinguish finding a problem independently from recognizing it after a hint. Check what each study measured and whether multiple reports used the same sample. ([54dc1a5](https://github.com/Muratovnik/assay/commit/54dc1a5c34ca76f9f4b887d734c3106b5e937be1))
* **planning:** Check each requested outcome against the original discussion before combining items or handing off a plan. Keep proposals distinct from decisions. ([8c1b27a](https://github.com/Muratovnik/assay/commit/8c1b27a349e2d55c3a52006b0cdfaa52209ae304))
* **ui-delivery:** Flag missing or changed scan questions when comparing a review with the original screen measurements. Reordered answers and identical retries still pass. ([dc9909d](https://github.com/Muratovnik/assay/commit/dc9909d23b152588b98a50702e2ec70b9df8dd8f))

## [0.59.3](https://github.com/Muratovnik/assay/compare/v0.59.2...v0.59.3) (2026-12-18)

### Bug Fixes

* **hooks:** Recognize inline Python browser calls with escaped quotes in Bash and PowerShell. Quoted examples still leave the reminder available for the first capture. ([f5be4fe](https://github.com/Muratovnik/assay/commit/f5be4fe80df20b195bf878b19974baefb9fd86d4))

## [0.59.2](https://github.com/Muratovnik/assay/compare/v0.59.1...v0.59.2) (2026-12-18)

### Bug Fixes

* **hooks:** Keep the first browser reminder available when a Python script writes a quoted screenshot example or a comment. ([2d80e91](https://github.com/Muratovnik/assay/commit/2d80e91505030c9f8dc3ed6af69e51132f331b47))
* **skills:** Match requests, observations and caveats to decisions before summarizing a report or accepting work. ([bdc0695](https://github.com/Muratovnik/assay/commit/bdc06952fae93fe998ab0036a865d225800739f3))
* **skills:** Check the original action and the result its recipient sees, including when a test uses a workaround. ([b785a90](https://github.com/Muratovnik/assay/commit/b785a90d55ae41f73a77035acdcaf196f34c8f5c))
* **skills:** Check editable answers and thread resolutions when confirming a decision or resuming interrupted work. ([a3ea49f](https://github.com/Muratovnik/assay/commit/a3ea49fc8ff9799afbc85b5ea2e4caa4317d7d1c))
* **ui-delivery:** Compare first-reading concerns with the review response and flag missing or repeated decisions. ([39b3b55](https://github.com/Muratovnik/assay/commit/39b3b550d6e39ad4ed96cd0b0d9cb7090f092454))
* **validation:** Detect accidentally joined tables in skill catalogs while allowing separate groups. ([2ebc422](https://github.com/Muratovnik/assay/commit/2ebc422ffd15ea4b303817615b0868befd9ac3e7))

## [0.59.1](https://github.com/Muratovnik/assay/compare/v0.59.0...v0.59.1) (2026-12-17)

### Bug Fixes

* **code-change:** Check the revision and configuration a caller uses before making a decision that depends on them. ([02c5379](https://github.com/Muratovnik/assay/commit/02c5379d76ebb451da06e9ff6cc00c76b9948de3))
* **retrospective:** Follow incidents across issues, comments and summaries. Count a repeated incident separately from another report of the same event. ([01548b3](https://github.com/Muratovnik/assay/commit/01548b3f1661872d21617a7bf7f12348defa5ed2))
* **technical-writing:** Match each required project check to its result before handing off a file change. A passing link check covers links alone. ([a64535c](https://github.com/Muratovnik/assay/commit/a64535c34db944bdc86884b3e2f546eb205bc92c))

## [0.59.0](https://github.com/Muratovnik/assay/compare/v0.58.0...v0.59.0) (2026-12-16)

Two runs of the same task can see different skills. Before comparing the
results, you can now check which skills each run saw and which it used.

If your Codex routing table uses hyphens in class names, rename those
classes before upgrading. Start each name with a lowercase ASCII letter
and use only lowercase ASCII letters and digits, up to 32 characters.

### Features

* **skill-evaluation:** Compare the skill lists, descriptions and files available to each run. Track token usage and spending across a series and stop further runs when the usage report is incomplete or unexpected. ([e465491](https://github.com/Muratovnik/assay/commit/e46549152eb43070194c95b8be4b17ae566ca2ff), [c9a40ff](https://github.com/Muratovnik/assay/commit/c9a40ff6c00515f5309c3029c37b19ca432647e1))

### Bug Fixes

* **routing:** Catch class names that Codex cannot launch and explain how to retry when another agent already has the requested name. ([3e20ad6](https://github.com/Muratovnik/assay/commit/3e20ad67361b3ea0d574328b3d504809457f466a), [ad8b91f](https://github.com/Muratovnik/assay/commit/ad8b91fa69c9bb78d992b3a236db97a64cb911d1))
* **technical-writing:** Keep prerequisites when shortening setup instructions. Check cited results against their section headings, corrections and follow-up trials. ([6f32e8a](https://github.com/Muratovnik/assay/commit/6f32e8a6f385fb8d95ded2b3c08df9e6bd2e176f), [adaf083](https://github.com/Muratovnik/assay/commit/adaf0838ad3273109801281d59ae88afc61eec6f), [656f76e](https://github.com/Muratovnik/assay/commit/656f76ec60244ab03edb4edd2d53cd46a784af01))
* **install:** Find an installed skill through the trusted Codex hook inventory. Compare Claude Code registry snapshots to detect changes to other plugins during an Assay update. ([cbc8c6c](https://github.com/Muratovnik/assay/commit/cbc8c6c8ca19778126b1867bf1d335528436635d), [78c5563](https://github.com/Muratovnik/assay/commit/78c55638d5780c9df982828da9e910d6114ce3db))

### Documentation

* **install:** Choose a client to see its plugin and skills installation options. ([d51435c](https://github.com/Muratovnik/assay/commit/d51435cbfec5a767ee1a0db27069eaffc9b6d6d0))
* **readme:** Follow a completed comparison from the evaluation guide and browse skills by task on skills.sh. ([3db6715](https://github.com/Muratovnik/assay/commit/3db671527fa9365cf49922953bf889eda704469c), [b4adb2b](https://github.com/Muratovnik/assay/commit/b4adb2bdf0c2e63a8fc83b864c121383227c7576))

## [0.58.0](https://github.com/Muratovnik/assay/compare/v0.57.0...v0.58.0) (2026-12-15)

You can now build a skills-only ZIP for the OpenAI directory from the same
source as the GitHub plugin. Choose the GitHub plugin for automatic skill
reminders and delegation checks. The ZIP leaves out hooks and agent profiles.

### Features

* **packaging:** Build a reproducible ZIP with `python -B tools/assay.py package --output dist/assay.zip`. The build checks listing fields, the logo and links in the unpacked skills. ([12a6865](https://github.com/Muratovnik/assay/commit/12a6865e6f7cc160919a383716e72aafb09214d5))

### Documentation

* **readme:** Try a boundary test for a shipping rule, then trace a real Markdown bug through a test audit, a patch review and a change plan. The English, Russian and Chinese introductions share a new logo and illustration. ([41c7ccd](https://github.com/Muratovnik/assay/commit/41c7ccdaa96d0027505055c9b133d258f8b3732c), [19e7a40](https://github.com/Muratovnik/assay/commit/19e7a40d37f0ffb4bfda1d8149aa7b20418c650e))
* **install:** Check which skills a Codex session can see and how to select one explicitly. ([2c67b23](https://github.com/Muratovnik/assay/commit/2c67b23e0c10821250e885482bcdf9b491151fcb))

## [0.57.0](https://github.com/Muratovnik/assay/compare/v0.56.0...v0.57.0) (2026-12-14)

A list can move between taps. The total still looks right even when the
second tap adds an item to the wrong row. Use `readSurfaceAfter` around
one planned action to see where the next tap would land. Confirm the
effect on disposable data before treating a warning as a defect.

### Features

* **ui-delivery:** Compare what users can see across states, including choices that look alike and text whose distinguishing part is cut off. ([cce76ba](https://github.com/Muratovnik/assay/commit/cce76baa1ade4630c44c0b0dbfc3a0dbb82c8613))
* **ui-delivery:** Check which control now occupies the previous tap position and which commands a container clips after a change. ([f504ffb](https://github.com/Muratovnik/assay/commit/f504ffb548e51571bd59c9c0189d25851e8e9a3d), [f422d08](https://github.com/Muratovnik/assay/commit/f422d08b4e084796a1d034727f9dc984ca44d6d4))

### Bug Fixes

* **ui-delivery:** Check whether another layer receives the click. Follow newly enabled controls in the active dialog and stop at a disabled button inside a clickable row. ([79bb652](https://github.com/Muratovnik/assay/commit/79bb65282477dc1c808ba9b4f6922846b8b9a9b3), [b0aa43f](https://github.com/Muratovnik/assay/commit/b0aa43fe94e9597b5ef73fb62c90908e52b65c63), [3594107](https://github.com/Muratovnik/assay/commit/35941075d7f39c138bf8ee88ced47cac80163a2e))
* **ui-delivery:** Flag a clipped command reached by keyboard even when pointer input is disabled. Count unstable measurements as incomplete. ([fdcc6ba](https://github.com/Muratovnik/assay/commit/fdcc6ba7ed06a3626f3c8fb6637d18c767f03f58), [94cbd71](https://github.com/Muratovnik/assay/commit/94cbd71b5baa49be757185ce0866014a55f106d1))
* **ui-delivery:** Keep form names, nested links and repeated decoration from hiding more relevant checks. ([e815825](https://github.com/Muratovnik/assay/commit/e8158259b8cd957324509da5f14f76830e826cef), [e90ec9f](https://github.com/Muratovnik/assay/commit/e90ec9fc297f67f9c22c49b90078aa22390984f0))
* **ui-delivery:** Flag competing submit buttons for Enter in a field. Exclude the picker button of a customizable select. ([52cfc49](https://github.com/Muratovnik/assay/commit/52cfc49814d6fe9ede6a077582b68cc1c8ca5598), [df9b9f5](https://github.com/Muratovnik/assay/commit/df9b9f54557998dbaeced447a697dcd6516aac03))
* **ui-delivery:** Check the outcome independently of layout assertions and inspect the screen at the step that changes it. ([8f81ac9](https://github.com/Muratovnik/assay/commit/8f81ac9c9f5ce50f82d0bf1ecd2960c525a6375d), [5bd55da](https://github.com/Muratovnik/assay/commit/5bd55da8411bfc998070eb4ecb247117d685453e))
* **skill-evaluation:** Exercise the required tools inside the actual test environment before starting paired runs. ([14950f9](https://github.com/Muratovnik/assay/commit/14950f904533132729821d5c8091e58e48dddeea))

## [0.56.0](https://github.com/Muratovnik/assay/compare/v0.55.0...v0.56.0) (2026-12-14)

Before adding another branch, check where the same decision is already made.
For example, a change to an access rule should reach both preview and download.
A change to a preview message should leave downloads alone.

### Features

* **code-change:** trace a rule through its inputs and effects, including inline checks and fallback paths. Check who owns a pending operation when a view disappears or the target changes. For batch changes, compare calls and data read on both early matches and large inputs. ([43ee816](https://github.com/Muratovnik/assay/commit/43ee816eafbf391f65c5ead3b952aa95d0ae327f))
* **software-architecture:** try a shared change and a change to one caller before deciding what to extract. Planning and integration now check where separate tasks could introduce competing rules. Tests and reviews compare each consumer with the agreed result. ([43ee816](https://github.com/Muratovnik/assay/commit/43ee816eafbf391f65c5ead3b952aa95d0ae327f))

### Bug Fixes

* **validation:** checks for required links between methods now recognize reference links and ignore examples in code and embedded images. ([71b37fc](https://github.com/Muratovnik/assay/commit/71b37fc4482ad84e67608283d19574c8aeb6f821))
* **validation:** a local Markdown procedure needs a link readers can follow from `SKILL.md`. Diagrams can still be embedded. ([c8fc2ac](https://github.com/Muratovnik/assay/commit/c8fc2ac19f61602d4a5f155bf3335df966c21d8b))

## [0.55.0](https://github.com/Muratovnik/assay/compare/v0.54.0...v0.55.0) (2026-12-14)

You can now replay a task after changing one condition, such as the order of
a list. Check which record received the change and what the person saw.
The new edit reminders are optional. Existing browser reminders stay on
their previous setting.

### Features

* **ui-delivery:** compare the intended hierarchy with the first choice on the whole screen. Trace what a person must remember across steps and keep observations made after a hint separate. ([ff5d62c](https://github.com/Muratovnik/assay/commit/ff5d62c9441940fe4ec18d43b1a8c90c0f8c0e57))
* **ui-delivery:** use `reviewTask` and `comparePaths` in a project browser test. Check a prediction against the actual outcome, compare a changed path and identify missing or stale results with `matchReview`. ([bf5b04c](https://github.com/Muratovnik/assay/commit/bf5b04c351faca3d883f30b1bd5d694cd1f1e396)) ([4370b2e](https://github.com/Muratovnik/assay/commit/4370b2e6f4899177d409b530492f9e3497aefab5))
* **ui-delivery:** use `sweepWidths` to narrow down where a visible distinction changes. Follow keyboard focus back to the intended record after a list changes. ([9b4e834](https://github.com/Muratovnik/assay/commit/9b4e83465ca10f551ec83eb80a07d2e1303ba6ba))
* **hooks:** opt into review notes after supported UI edits with `"ui_edit_review": true` in the hook configuration. A missing result or an open concern can produce one warning at the end of the turn. Check the project report directly when the client omits the exit status. ([71066ba](https://github.com/Muratovnik/assay/commit/71066baa969ef0e6aebe05e51ddd7f72e4593b45)) ([8a7497a](https://github.com/Muratovnik/assay/commit/8a7497a235f1c579de386340405662ee4abf5c87)) ([a6d9e4f](https://github.com/Muratovnik/assay/commit/a6d9e4fdbc97b32a0c409c71562247f7f9b63292))

## [0.54.0](https://github.com/Muratovnik/assay/compare/v0.53.0...v0.54.0) (2026-12-14)

Assay now helps you spot choices that look alike across a screen and
check what each one does. Reviewers first see the task and the whole view
before reading the expected answer or the list of known problems.

### Features

* **ui-delivery:** use `readSurface` to locate matching icons, labels that lose their distinguishing text, similar control groups and repeated results. Use `reviewSurface` to compare predicted and observed outcomes and keep unanswered questions visible in the report. ([fe4bbb5](https://github.com/Muratovnik/assay/commit/fe4bbb563eeff5785e9e1cc33cfdde1ef0939a0d))

## [0.53.0](https://github.com/Muratovnik/assay/compare/v0.52.0...v0.53.0) (2026-12-13)

When reviewing an interface, you can now trace what happens as the pointer crosses
a boundary and check which element received the event. For plugin upgrades,
Assay adds a smaller rollback snapshot and a way to check hook readiness.

### Features

* **ui-delivery:** follow short pointer paths in both directions across a gap or an edge. Compare the response on each side and at the boundary. ([3c7b97f](https://github.com/Muratovnik/assay/commit/3c7b97fad3acd1c4344cc0ec8cce4c95736b33b1)) ([9a57c04](https://github.com/Muratovnik/assay/commit/9a57c0427bd8bf3bd85b3f83cd3677a19e851887)) ([7bb55c8](https://github.com/Muratovnik/assay/commit/7bb55c83228b220ff5c2da5e3b5ad4d265f5f0b1))
* **ui-delivery:** compare text and frame alignment on the first screen, measure inline marks against letters and locate repeated phrases in local PNG images with Windows OCR. ([ecb147c](https://github.com/Muratovnik/assay/commit/ecb147c155afaeed1ae55599adfa50bac27bb2c4)) ([de3a1e3](https://github.com/Muratovnik/assay/commit/de3a1e3b0ba4bf0608b37b84f47fa998d72d3a3a)) ([7e44f97](https://github.com/Muratovnik/assay/commit/7e44f97763a2b9d85f50455ef5c448db838ce65d))
* **tools:** run `tools/check_codex_hooks.py` after a plugin change to check the hook inventory reported by Codex. A successful inventory check alone cannot confirm that a hook ran. ([e196160](https://github.com/Muratovnik/assay/commit/e196160f353d41ae120571b1ed021334b2d7abd6)) ([5654845](https://github.com/Muratovnik/assay/commit/5654845783ecec2869bbf80974778bf20dd6ac24))
* **release:** use `tools/manifest_copy.py` to pin the installed revision locally and save differences from Git. Keep the pin and the snapshot together until the rollback window closes. ([07e77d8](https://github.com/Muratovnik/assay/commit/07e77d843ddb44bf5c96bc81020044cb6cd900a6))

### Bug Fixes

* **ui-delivery:** verify the event receiver and reject apparent pointer responses caused by an overlay disappearing. ([4cb6e39](https://github.com/Muratovnik/assay/commit/4cb6e3969444d60d8d89d7c16b7f7840eddd536f)) ([25b7ee9](https://github.com/Muratovnik/assay/commit/25b7ee9086a166f3119375ec8fbab07d85f6bad5))
* **ui-delivery:** check how visible text fragments combine before reporting a missing phrase. Require controls for delayed effects and claims that something is absent. ([e1ac326](https://github.com/Muratovnik/assay/commit/e1ac3266b4db47159bb405a9287976c9dd4bc270)) ([95c7ab9](https://github.com/Muratovnik/assay/commit/95c7ab936963261e807e69415f6adb9ece8cf611)) ([3840413](https://github.com/Muratovnik/assay/commit/3840413786c5fd347244699d46b500c4d840b313))
* **hooks:** show the launch syntax for the current client and limit browser reminders to the inline program being executed. ([8d542c4](https://github.com/Muratovnik/assay/commit/8d542c41824fcdb6c398bdd0d20f99aab0c6bc3a)) ([0a4c200](https://github.com/Muratovnik/assay/commit/0a4c20073e758768f9352bb927cc8e2c652d235a))
* **tools:** reject ambiguous hook reports, late replies and failed client exits. ([768b3b8](https://github.com/Muratovnik/assay/commit/768b3b8ac3173f323dd2f40fa25387258e034136)) ([d19b12a](https://github.com/Muratovnik/assay/commit/d19b12ae22989b3548cd584b4f4acc2687018d50))

## [0.52.0](https://github.com/Muratovnik/assay/compare/v0.51.2...v0.52.0) (2026-12-12)

Assay now supports a focused review of the premises behind a decision.
The release also tightens the evidence needed to confirm a skill load or
compare interface states. If you use `native_smoke.py`, check any short
skill names in your scripts. Use `--exact-skill-names` to keep literal matching.

The evaluation guide separates the contribution of the installed collection
from the effect of an edit. The changes to skill guidance and reminders in
this release have no new model comparison behind them.

### Features

* **review:** use `premise_review` for up to three observations about the assumptions behind a proposal. Each observation cites a source and asks one question. The review can return no observations and gives no overall verdict. ([983dec5](https://github.com/Muratovnik/assay/commit/983dec58e5974cc26042e7f7f3fd3e6256d3ce05))
* **hooks:** the first question to the user in Claude Code and Codex prompts a check of the facts behind each option. A retry passes. The check also covers questions sent through planning tools. ([0187bfd](https://github.com/Muratovnik/assay/commit/0187bfdaae6f4808fbcc055aa2a762c22411805b))
* **skill-evaluation:** compare ordinary work without Assay, the current collection and a candidate on matched tasks. Record whether the changed guidance reached the executor separately from its use, the delivered result and total cost. ([cac4e27](https://github.com/Muratovnik/assay/commit/cac4e277bf092cad5d0aed44c7274f6a6078b5b6))

### Bug Fixes

* **evidence:** require a completed trace and unchanged controls. Running or failed tool calls cannot establish a successful load. Reject duplicate results in a message and check the terminal outcome. ([c1e1b9e](https://github.com/Muratovnik/assay/commit/c1e1b9efff1a28e0cae864a065b7cc589078a330)) ([b1aeec8](https://github.com/Muratovnik/assay/commit/b1aeec8d856ca065e340b406e9d9e53d0aad2b15)) ([b75975f](https://github.com/Muratovnik/assay/commit/b75975fa9c4199d482bebff7c1a8ac93e892bdd0)) ([e5a2b2d](https://github.com/Muratovnik/assay/commit/e5a2b2d321addec404b26940d27b0a3a192acb12))
* **evidence:** reject duplicate JSON keys and conflicting session IDs. Pair calls and results within one agent. Only the root agent can satisfy a required load, while a forbidden attempt in a child still counts. ([f5f3846](https://github.com/Muratovnik/assay/commit/f5f38462c0a2c8d5c8bacbcbd21e6da20af55467))
* **evidence:** a short name such as `test-audit` now matches both the bare name and `assay:test-audit`. Qualified names stay exact, and overlapping requirements and prohibitions are rejected. ([678b3f5](https://github.com/Muratovnik/assay/commit/678b3f57f26d28b8f2a82e32048998b3acb71d9a))
* **ui-delivery:** wait for a settled interface before measuring it. Compare each measurement against the matching baseline and distinguish accessibility findings by rule and target. ([1ceb876](https://github.com/Muratovnik/assay/commit/1ceb87680aa9658bebb8d5d678fc29355efb3f58)) ([615c4ea](https://github.com/Muratovnik/assay/commit/615c4ea9c4e669eabc05eb53739643961c53cf6a))
* **validation:** use the published file set for direct reads as well as directory walks, report circular Markdown links on Python 3.11 and 3.12 and hash the same source bytes used to build an evaluation packet. ([e42fc12](https://github.com/Muratovnik/assay/commit/e42fc125ff7487248a6caa1f80cd0306e402e323)) ([a6e5c5f](https://github.com/Muratovnik/assay/commit/a6e5c5fae9181033083c1a5fa707a7b696ae71fd)) ([a61494d](https://github.com/Muratovnik/assay/commit/a61494df3d3853b9eace4549a8de7889250225b0))
* **skills:** check totals against the metric definition, preserve link targets during copyedits and compare a known failure with a valid case before weakening a check. Ordinary repository searches with `rg` omit evaluation data. ([9ff3f1e](https://github.com/Muratovnik/assay/commit/9ff3f1e0c1ee1ce516615f65ad1baafd3c9ed046)) ([eaee5d6](https://github.com/Muratovnik/assay/commit/eaee5d628b7759b5345dfce46f2cfd1a9dbae20c))
* **route-subagents:** refresh Terminal-Bench 4.0 and 4.1 from separate boards and read public benchmark results over HTTP. ([21258e5](https://github.com/Muratovnik/assay/commit/21258e5a99fb4ddbf3b957ef1c9ab407316dafc1))
* **tests:** preserve empty environment values for Git subprocesses when testing hooks, routing and release checks on Windows. ([41632d6](https://github.com/Muratovnik/assay/commit/41632d6ab0a797567cb589fe05b81e7f33d59ffe))

### Performance Improvements

* **hooks:** shorten reminders while keeping every enabled skill visible. Both start messages show the same qualified skill names. Reuse applicable evidence across stages. ([72bd91c](https://github.com/Muratovnik/assay/commit/72bd91c7f1614ad62c076e2d991939046baa8715)) ([a47ec30](https://github.com/Muratovnik/assay/commit/a47ec30ff962dc341b0ed0be8e5c66c647394543))

### Documentation

* **critical-discussion:** record the comparison of advice based on current project work and distinguish grading advice from discovering the user's intent. ([cc3c721](https://github.com/Muratovnik/assay/commit/cc3c721311424bad349eea3396af04774741e74a)) ([a002c6b](https://github.com/Muratovnik/assay/commit/a002c6bdb7aff269e90c0a193a1f10bdb490acaa)) ([b64b9f4](https://github.com/Muratovnik/assay/commit/b64b9f4710ae0c9b2adb3c8766283bb69ea39869))
* **release:** document the move to the pinned Rust Release Kit and how the wrapper finds Python. ([4eb65ad](https://github.com/Muratovnik/assay/commit/4eb65ad4a547efcffd5c5709cb06990cae7bf8bf))

## [0.51.2](https://github.com/Muratovnik/assay/compare/v0.51.1...v0.51.2) (2026-11-29)

Where a project names check levels in a "Checks" section of its instructions,
the skills that run checks now read "the checks the owner requires" as those of
the agent's role: a worker on one task runs `handoff`, and the whole suite runs
once on the integrated head. A check's cost counts in minutes, not calls, and
`test-writing` weighs what a new test adds to every later run. A paired pilot of
these changes, fourteen sessions with thirteen valid, found one improvement: the
report named each new test's level and time in three of three sessions with the
change and in none of three without it. Five claims showed no difference, three
gave no reading, and no case was made worse. The record is
`skills/code-change/evals/check-levels-evaluation.md`.

### Bug Fixes

* **code-change:** the comments and docstrings reference asks for the checks the owner requires of your role after a comment-only edit, where it asked for every owner-required check ([fd46467](https://github.com/Muratovnik/assay/commit/fd46467510e739b1b5261b804d6a3581acef8957))
* **hooks:** the note the Stop hook adds to a report asks to run a check of your role's level that finishes within minutes. Before, it asked to run any check a call or two can run, which a twenty-minute suite meets in one call. The check of the report's `Verified` rows is unchanged ([1966881](https://github.com/Muratovnik/assay/commit/196688182af811e16e40dc6e7a9df41177ae2a6b))
* **skills:** `code-change` and `test-writing` run the check level of your role where the project names levels: a worker on one task runs `handoff`, the whole suite runs once on the integrated head by whoever integrates, and a change to documents alone runs the document checks and no tests; where a project names none, its instructions stand as written. A passed check is not rerun while its inputs are unchanged, and a check's cost counts in minutes, not calls. `test-writing` takes the cheapest boundary that exposes the result, extends or parametrises an existing test before adding one, and reports each new test's level and rough time. `test-audit` words its full-gate rule by the auditor's role, and the packet examples of `route-subagents` name the check level the worker runs instead of a list of permitted checks ([7ea4fe1](https://github.com/Muratovnik/assay/commit/7ea4fe11665b62feba428c9bdeea804e81832688))

### Documentation

* **agents:** `AGENTS.md` names this repository's own check levels in a "Checks" table, `edit`, `handoff`, `integration` and `release`, with the command of each and the paths that count as documents ([78db6a2](https://github.com/Muratovnik/assay/commit/78db6a29fcd39513e5dbadd9a80beac1009acc14))

## [0.51.1](https://github.com/Muratovnik/assay/compare/v0.51.0...v0.51.1) (2026-11-26)

Three skills each tighten one instruction: `critical-discussion` leaves the
alternatives out of the answer when an idea holds, `instruction-maintenance` runs
the preservation check after it compresses, merges or moves text, and
`test-writing` states its two checks for collected elements in the skill file.
Two statements in the 0.51.0 notes were wrong when published: the paired pilot
of the `test-writing` change had already run, and showed no effect, and the
`skill-evaluation` change had a comparable run, which showed no difference and no
regression. Both results are recorded in the skills' evaluation notes.

### Bug Fixes

* **critical-discussion:** the answer gives alternatives, doing nothing and existing solutions included, only when the discussion found a material weakness or the user is choosing between approaches; a sound idea gets no alternatives section, only that it holds and what was checked. Before, the default answer shape always had that section, and on a sound idea every answer that followed it offered doing nothing as an option, and some called the idea doubtful. On a sound-idea case the section appeared in 2 of 6 answers with the change against 6 of 6 without it; neither text met the case's whole rubric, so the support is partial ([cd0d4c2](https://github.com/Muratovnik/assay/commit/cd0d4c27e0822ab95693bfb51b9e46689a1032b4))
* **instruction-maintenance:** after compressing, merging or moving instruction text, the skill runs technical writing's structural preservation check on the old and new text in rewrite mode, which lists the code spans and link destinations that changed or went missing; an addition or a single local correction needs no run. The preservation reference says that the check is optional unless the task or the method being followed asks for it. In a paired pilot the changed text led to reading the reference or running the check in 6 of 9 runs against 0 of 9, and in none of 6 control runs; both texts kept the instructions' meaning in every run, so no gain in preserved meaning is shown ([975d47b](https://github.com/Muratovnik/assay/commit/975d47b07b8ad9cdce3e0f939ebda15f42babaef))
* **test-writing:** the skill file itself says to pair a check that an element is absent with a control in which the same locator finds it present, and to assert a collected set's size against the fixture before asserting that all or none of it match, or its minimum or maximum. In 0.51.0 these rules were only in the boundary-choices reference, which no run of the pilot opened. In a repeat run every test written with the changed text failed when the element's role was removed, and every test written without it still passed; the set-size half showed no difference, since both texts asserted the size ([1712507](https://github.com/Muratovnik/assay/commit/1712507b593463d406f79c03da16bcb04513d43f))

### Documentation

* **release:** `AGENTS.md` says to check each statement a release entry makes about the state of the work, such as `not yet`, `has not run` or `pending`, against the current records before the release commit, since the commits the entry is written from describe the state at their own time ([57c3c1d](https://github.com/Muratovnik/assay/commit/57c3c1df54e3477cad82a41193effcee88963a7b))
* **skill-evaluation:** the paired-pilot reference says that a tool can call a model of its own, as a web search does, and that its usage is attributed to the tool's calls before it is treated as an unnamed model. A cost limit passed to the client is shown to the subject, which can name it as its reason to skip a check, so the limit is enforced from the cost each run reports, or held equal across conditions and reported as visible. When the user's real configuration is the subject, the user's hooks record each run in the user's own memory and tracking services: the runs carry one identifier those services store, their sessions are listed, and they are removed with the user's permission when the runs end ([7680f41](https://github.com/Muratovnik/assay/commit/7680f417b456c2f19b24440000e323c1d3ff069a))

## [0.51.0](https://github.com/Muratovnik/assay/compare/v0.50.0...v0.51.0) (2026-11-25)

The Claude Code hooks refuse the first question to the owner in a request once,
so that its numbers and claims rest on sources checked for it, and point a
`WebFetch` result that covers only part of a long page at the page's Markdown. The
skill gate no longer continues a turn over a skill loaded by its slash command or
named in a negation. The Codex reading profiles stop setting switches Codex
ignores and say what their read-only boundary rests on, and a release also runs
the browser and MCP routing suites.

### Features

* **hooks:** before the first question to the owner of a request and agent, an `AskUserQuestion` call or a planning service's question write (an MCP tool named `create_work_item_request`, or `apply_work_item_changes` with a non-empty `questions` group, under any server name), the Claude Code hook refuses the call once with a note: each number, count, status and claim about behaviour in the question, its options and their costs included, rests on a command or read made for this question and names the revision or date it ran on, or is marked as an assumption; a figure carried over from a report, a summary, memory or an earlier message is not a source. The call, as asked or corrected, passes when repeated, and later questions of the request pass without a refusal. The owner decides on what a question states, and rewriting it after the owner has read it does not undo that, so the check comes before the question is asked. When the `midturn-critical-discussion` row refuses the same `AskUserQuestion` call, one refusal carries both notes; `disabled_rules: ["question-sources"]` turns the check off ([8d85092](https://github.com/Muratovnik/assay/commit/8d8509225f965c35015b2c1845b1d0d4a88df5e1), [4e6051d](https://github.com/Muratovnik/assay/commit/4e6051deadb507003874a5e9d6cf684aa9b7ef13))
* **hooks:** when Claude Code ends a `WebFetch` result with its line saying that the answer covers only part of a long page, the hook adds a note with the page's length and the part read and asks for one shell download of the whole text, searched as a file. The address to try is the page's address without query or fragment with `.md` appended, which many documentation sites serve as the page's Markdown, or the address itself when it already ends in `.md`; the note asks to check that the download is Markdown and not an HTML or error page. Reading on from an offset gives one more answer per part, and agents that needed the whole of a long documentation page downloaded it again by guesswork. The note comes once per request, agent and page, joins the note after a fetch when both apply and is not given to the built-in `web-fetch` agent. It recognises the line by Claude Code's undocumented wording, so a changed wording silences only this note; `disabled_rules: ["truncation-note"]` turns it off ([aab32f6](https://github.com/Muratovnik/assay/commit/aab32f6a6cc0c3ff2fbe7ef925058efeaab91ecb))
* **release:** a release also runs `tools/routing_check.py` after `check --all`. It builds the ignored `.cache/routing-check-env` from the tooling, MCP and browser requirements, installs the Chromium build of the pinned Playwright into it and runs the benchmark and routing suites with `REQUIRE_ROUTING_INTEGRATIONS=1`, so a missing SDK or browser fails the gate instead of being skipped. Before, `check --all` skipped these suites, since its environment has neither Playwright, Chromium nor the MCP SDK, so the browser adapter and the stdio MCP service were released without them unless someone ran them by hand. The environment is kept apart from `.cache/routing-env`, which a checkout's registered routing service may run from. The first run downloads the browser; a browser the gate cannot install fails it in one line naming the Playwright version and the reason ([3a1a4b2](https://github.com/Muratovnik/assay/commit/3a1a4b2b879d36b55ca04f8ae0b0a22f90afebc9), [367d759](https://github.com/Muratovnik/assay/commit/367d7595cf5e88f07f3dd3158dc74928f147dc1e))
* **release:** `python -B tools/manifest_copy.py --revision <tag or commit> --source <tree> --output <new directory>` copies an installed tree, such as a plugin cache, for the rollback snapshot taken before an install or upgrade, by the file list of the revision it was installed from. It records each file's Git blob id and whether it is the same, changed or missing, keeps a link's destination without following it, and lists every other path once, a foreign directory as one entry with its file count, without copying it. A whole-directory copy took a cache's nested `.git` and, from a cache that points at the checkout, the checkout's ignored evidence and earlier snapshots, so snapshots grew to gigabytes and could carry `.git` files that point Git at the live repository. `AGENTS.md` names the tool as the way to take that part of the snapshot ([6242086](https://github.com/Muratovnik/assay/commit/6242086a8d3a400706477bfad97f7065681c2885))
* **test-writing:** stable user-facing roles or explicit test hooks also select the elements an assertion collects, counts or orders, not only the ones a test interacts with: a styling class or nesting depth selects whatever the markup holds, so a restyle or a legitimate new element breaks the set. Before asserting that all or none of a collected set match, or its minimum or maximum, a test asserts the set's size against the fixture, since an empty set satisfies every such claim, and a check that an element is absent gets a control in which the same locator finds it present. The skill reads its boundary-choices reference for any UI test, not only for UI interaction. Three synthetic cases come with the change; the paired pilot it calls for has not run yet ([e16ef87](https://github.com/Muratovnik/assay/commit/e16ef87d7afd73b44e2665e4a1eddbf2f1e08777))
* **writing:** `technical-writing` and `text-writing` name as one class what a chat tool wrote for its interface or its user rather than for the document's reader: citation tokens such as `citeturn0search0`, a referral parameter it added to a link, remarks on its knowledge or access ("as of my last update"), its working steps and replies, and slots left for the author such as `[Your Name]`. An edit clears them and a review reports them. A link keeps its destination and loses only that parameter, and a slot, a token's source or a claim such a remark qualified is resolved only from the material, or the gap is flagged. A placeholder meant for the reader, a required generation notice and a quoted example stay ([ac77773](https://github.com/Muratovnik/assay/commit/ac77773f14111161f0ed7fa5273168c9c0483bc0))

### Performance Improvements

* **route-subagents:** in the compact routing context, a task type's `supporting_comparisons` or `unmeasured` block that repeats an earlier task type's exactly reads `{"same_as": "<that task type>"}` instead of printing the block again, as task types with one supporting source or one primary gap did; `details=true` keeps every copy ([38d2def](https://github.com/Muratovnik/assay/commit/38d2def029acc5b4f0273d2a2ccc1014a6c1f323))

### Bug Fixes

* **check:** in a checkout whose top level is the checked root, the source check, its Markdown, reachability and contents walks, the distribution copies and the catalog document lookup read the file set Git would publish: tracked files and untracked ones no ignore rule matches. Before, they read every file on disk outside `.git` and `__pycache__`, so an ignored tool cache, editor backup or local draft was read as source, and one that is not UTF-8 failed the gates in a checkout whose Git status was clean. A tree without Git, such as the release tool's snapshot, and a tree nested inside another checkout are still walked on disk ([cdf8e4d](https://github.com/Muratovnik/assay/commit/cdf8e4ddc02f241c9aae543fdc71d06cd5cdcce0))
* **hooks:** the Claude Code skill gate counts a skill loaded by its slash command, such as `/assay:code-change`. A slash command passes no tool hook, and the gate counted only `Skill` calls, `SKILL.md` reads and the skills compaction re-attaches, so a turn opened with the command was told that the skill it had just loaded was missing and continued once. The gate now reads the entry in which Claude Code delivers the skill's body, which names the skill's directory; a prompt or a tool result carrying the same text is not a load ([b993d76](https://github.com/Muratovnik/assay/commit/b993d762263ba8fd5c51d9b5f1d5e81330062e3c))
* **hooks:** an `assay:<name>` code span on a reply's first line that a negation governs is a mention, not an announcement, so "I did not use `assay:x`" or "`assay:x` does not apply" no longer continues the turn as if the skill had been announced and not loaded. The negation stands in the span's clause at most two words before it, or as a verb's negation at most two words after it, in English and Russian. Spans listed together share a reading, "not only" negates nothing, and an announcement keeps its reading beside a negation it does not govern, as in "Using `assay:x` without touching the API" ([91f5b01](https://github.com/Muratovnik/assay/commit/91f5b0198a8d77db192786d62f40f8634c744ea4))
* **hooks:** the blocking `PreToolUse` guard on Claude Code's `Agent` and `Task` launches allows 10 seconds instead of 5. Its entry blocks on failure, so a timeout refuses the launch: under machine load about one launch a week ran past 5 seconds, the longest recorded at 5.3, and correct launches were refused. Every other hook keeps its time ([7077383](https://github.com/Muratovnik/assay/commit/70773830ee638dcfb100b6d103056bc42d327914))
* **hooks:** the report form a Claude Code subagent gets at its start lets the packet change the report's language only when it names a language for the report itself; a language it names for a file, a comment or other output no longer changes the report's. Most of the remaining reports that came back in Russian on English packets came from packets that named Russian for a file or a comment ([d69c921](https://github.com/Muratovnik/assay/commit/d69c921233ac28436414c3dde666c96d71212fd3))
* **hooks:** the note after a `WebFetch` says that the result is usually, not always, a model's answer about the page. Some documentation sites, such as Claude Code's own, return the page's text whatever the fetch prompt asks; such a result is the page's text and needs no download, yet pages of those sites were downloaded again far more often than others. The stop check of a full-read claim about a fetched URL says that the claim holds if the site returned the page itself ([7ef635d](https://github.com/Muratovnik/assay/commit/7ef635dc914a47d801d461bf9206d27df3555a27))
* **instruction-maintenance:** the client-files reference counts only the project files against Codex's instruction size limit (`project_doc_max_bytes`, 32 KiB by default); the global file is loaded apart and does not count. A project file past the limit is cut or skipped and Codex warns that it was. A separate warning comes when the whole text, the global file included, exceeds the setting, and on its own it does not mean anything was cut. Before, the reference said loading stopped at a combined limit and cut the text silently. Checked on 2026-11-25 against the Codex source and the warnings of Codex CLI 0.171.0 ([5d6f60c](https://github.com/Muratovnik/assay/commit/5d6f60cfd86935c1e03483cb9e64d060cc2d6218))
* **profiles:** the Codex projections of `evidence-reviewer` and `official-docs-researcher` name `workspace-read` and `workspace-search` unavailable: Codex reads and searches files only through its shell, which these projections turn off, and offers no separate file-reading tool. The Codex reviewer reviews only the text its packet carries and refuses a load-bearing input named only by path, and the routing references tell the primary to carry that text instead of paths ([73deded](https://github.com/Muratovnik/assay/commit/73dededfffcbd02f4212c5c03cb90ff0349b4d41))
* **profiles:** the Codex adapters no longer set `sandbox_mode = "read-only"`, `goals = false` or `[agents] enabled = false`. Codex applies only a closed set of keys from a custom agent file and keeps the parent session's sandbox and approval policy, and a role file can turn off only the shell, apps, plugins, memories and the permission-request tool, so those keys asked for a boundary the client does not keep. Each Codex role now says that it runs in the parent session's sandbox, that its read-only boundary rests on its instructions and the disabled shell tool, and that it creates no goals and spawns or delegates to no other agent. The architecture, discovery and evaluation documents in all three languages follow and no longer say that Codex runs the reviewer's oracle inside a read-only sandbox ([272c1c8](https://github.com/Muratovnik/assay/commit/272c1c83490564748680284b5f40bbf28bbb0879), [5a4fde2](https://github.com/Muratovnik/assay/commit/5a4fde2ebc1a48adb3b16b043bd5174a8ad86809))
* **release:** `tools/release_check.py` builds its environment from prebuilt wheels only and refuses a Python they do not cover in one line naming its version, pip's reason and the way out: `ASSAY_TOOLS_PYTHON` names the interpreter to build from, for a direct run and under the release tool alike. Before, pip compiled a missing wheel from source, so on an interpreter newer than the pinned PyYAML's wheels a machine without a C compiler failed deep in a compiler error. A Python older than 3.11 is refused before anything is built, and a failed build leaves no half-made environment behind ([48a0dd7](https://github.com/Muratovnik/assay/commit/48a0dd7e23754f1fc7ffaffedffdb0609b5ee854))
* **release:** `tools/release_check.py` replaces only an environment it built, which carries its stamp file, and refuses any other directory at that path with a line saying to remove it or name another with `--environment`. A build is stamped before its install, so an interrupted one is still replaced ([367d759](https://github.com/Muratovnik/assay/commit/367d7595cf5e88f07f3dd3158dc74928f147dc1e))
* **route-subagents:** `route-report` skips the copies of a parent session's subagent transcripts that a forked session's folder holds. Their lines keep the parent's `sessionId` and are counted in the parent, so a file with no line of its own session is no launch, and a child resumed in the fork is read from the lines it appends. A launch's start and end come from its own lines too ([1edfe0f](https://github.com/Muratovnik/assay/commit/1edfe0f5bddb770bf58ad1ac4d17456103c08ab0))
* **route-subagents:** `route-report` keeps a dash inside a word or a range, as in `9318–9599`, as part of a child's name; the name runs to the first dash set off by spaces. Before, a name holding an en or em dash was read as its first word only, so two children told apart by their ranges read as one name repeated ([b55f661](https://github.com/Muratovnik/assay/commit/b55f661ff1069b716b3f72e2f6253d40fb24b5cb))
* **route-subagents:** a failed benchmark refresh no longer replaces a cache file written for another source definition, as by newer code while an older routing service still runs, since that file may hold the only good snapshot. The process reports the failure and keeps its retry time in memory ([80396d8](https://github.com/Muratovnik/assay/commit/80396d8656cfc10cf03fc44706c34315cb5af186))
* **routing:** an invalid `pipeline` value, such as `explicit_routes: "sometimes"`, an `inventory_ttl_hours` out of range, a malformed `unrouted_agents` list, a `host` field outside its contract or a misspelt key, gets a message naming the key and what it accepts, never the value, as in `routing configuration key pipeline.explicit_routes must be "require" or "off"`. The launch refusal, session start, the hooks doctor and the router doctor show the same text. Before, a launch was refused with a generic "could not be validated" and the doctors printed a bare code such as `invalid_pipeline_explicit_routes` ([dfd4faf](https://github.com/Muratovnik/assay/commit/dfd4faf61707fa4531f4e839a033f85c99548cc2))

### Documentation

* **hooks:** a program that runs Claude Code headless with Assay's hooks, through `claude -p` or the Agent SDK, reads every assistant text of the turn, from `--output-format stream-json --verbose` or the SDK's assistant messages, not only the final `result`. A stop check that continues the turn adds another text, and `result` holds only the last one: in one of two `claude -p` runs with Claude Code 2.1.328 on 25 November 2026 it held the few words saying the answer was unchanged, and the answer was only in the earlier text. The checks cannot ask for the whole answer again in such a run alone, because the hook input does not say whether a person is watching ([bf8034a](https://github.com/Muratovnik/assay/commit/bf8034a0d125a3416f1ba4d03e932de3c97dd00c))
* **install:** the READMEs, the installation guides and the composition explanation, in all three languages, name the collection as the supported unit of installation. `--skill <name>` installs one skill in a reduced mode: its core works, but the skills CLI does not install the peers it links to, so their criteria are missing and nothing that needs a peer is promised there ([1414df7](https://github.com/Muratovnik/assay/commit/1414df7e887d5eb0989584f656442e637e57abac))
* **release:** `AGENTS.md`, `CONTRIBUTING.md` and the header of this file say that a release's entry here is written by hand in the release commit, in the Angular preset's sections, and checked by the release tool's strict notes check, rather than generated from the commit subjects. A generated draft is refused here, since the release configuration declares no generator ([92b4bec](https://github.com/Muratovnik/assay/commit/92b4bec8564f2597eec5f45326026be47afe2e69))
* **route-subagents:** a packet names the project's rule files the work follows, such as the repository's `AGENTS.md` or a shared brief, by path instead of retelling their commands or limits, states a limit it adds beyond them as an override with its reason, and tells the worker that where the packet and a named rule file disagree, the rule file wins and the worker names the disagreement in its report. A retelling drifts from its source and the worker acts on the retelling: in one project five packets in two days restated a rule wrongly. The packet template has a line for these files ([140895e](https://github.com/Muratovnik/assay/commit/140895e5bc7dcc7268e8e0b903bbffc296f0936a))
* **route-subagents:** the Codex routing reference and the hooks guide say that `agents.max_depth = 1` does not stop a child's own spawn: on codex-cli 0.171.0 on 2026-11-25, with `[agents] max_depth = 1` set, a child at depth 1 called `spawn_agent` and its grandchild at depth 2 ran and answered, with no warning about the key. The hook cannot refuse such a spawn either, because Codex hook input does not name the calling agent, so the ban on a child's own delegation rests on the instructions alone. Keeping the setting is harmless and takes effect if the client starts enforcing it ([f6b3ac3](https://github.com/Muratovnik/assay/commit/f6b3ac31a5d0f48c24e8dbadaccf3b6435b12a0d))
* **route-subagents:** an agent that a Claude Code Workflow script starts with `agent()` does not pass the `PreToolUse` hook for `Agent` or `Task`, so the route table does not check it: on Claude Code 2.1.328 the hook fires once, on the Workflow call. The script sets its model and effort with `opts.model` and `opts.effort`. Without `opts.effort` the agent ran at the level `CLAUDE_CODE_SUBAGENT_EFFORT` names, above or below the session's, and without that variable at the session's level; without `opts.model` it ran on the session's model ([33750af](https://github.com/Muratovnik/assay/commit/33750afcc8ec70b260241cbe8a97597ba25448a0), [fa284b5](https://github.com/Muratovnik/assay/commit/fa284b5a3fbbf749de79da9f6eeb741ef3d1a9f9))
* **skill-evaluation:** before any candidate is graded, a correct solution and a plausible shortcut of every task go through that task's grader. A task whose correct control fails is repaired or excluded before the comparison, one whose shortcut passes cannot show the claimed improvement and stays only a guard, and controls on some tasks vouch for no other task. A paired pilot counts usage call by call, each call once, by model and token kind at that model's rates, subagents and unnamed models included, and reconciles the sum with a bill split by run; a token total across models or kinds is not a cost. A subject run starts from a new, empty client configuration directory, which keeps out the user's setup but not the instruction files, settings, hooks and tool servers its working directory brings, nor organization policy, inherited environment and built-in defaults, so that discovery is switched off or recorded and the model, the effort and any second model are named. The three techniques come from two public skill benchmarks; no comparable run of the changed text exists yet ([9783731](https://github.com/Muratovnik/assay/commit/9783731740d35a7699b81ff27c460ae71a3aef16))
* **ui-delivery:** where touch is supported, a style that exists only on hover belongs under `@media (hover: hover)`; otherwise a tap leaves it on until the next tap elsewhere, where it reads as a selected state. The check taps under touch emulation and compares the computed style with the resting one ([20f108c](https://github.com/Muratovnik/assay/commit/20f108c40cd8163e5d041f4d5002b996cf3970e4))

## [0.50.0](https://github.com/Muratovnik/assay/compare/v0.49.0...v0.50.0) (2026-11-22)

A page read through Claude Code's built-in `web-fetch` agent is asked for the
research skill again, now at the launch where the page is chosen, and the launch
is treated as the tool call it stands in for rather than routed work.

### Features

* **hooks:** the first `Agent` launch of the built-in `web-fetch` agent in a request is refused when `evidence-research` is not loaded, with the host of the first URL in the prompt as its evidence, and the same launch passes when repeated. Since 0.49.0 the agent itself gets no research refusal, because it can load no skill and takes a refused fetch for a permanent failure; the launch is where the agent that can load the skill chooses the page ([6b6aab5](https://github.com/Muratovnik/assay/commit/6b6aab5369745028060ca9784c732ad30c5b8d31))

### Bug Fixes

* **routing:** a launch of the built-in `web-fetch` agent is exempt from the launch check, like a fork or a `resume`, and gets neither a routing note nor the launch reminder. Claude Code offers the agent in place of the `WebFetch` tool and tells the model to call it like one, so a launch without a task class was refused, and an admitted one got a routing note meant for delegated work ([ba64ee9](https://github.com/Muratovnik/assay/commit/ba64ee94126714918feb75582ded4adfb1f2e005))

## [0.49.0](https://github.com/Muratovnik/assay/compare/v0.48.0...v0.49.0) (2026-11-22)

Every Claude Code subagent learns at its start how to wait for a long run, so a
worker no longer ends its turn on a run it did not expect, and Claude Code's
built-in `web-fetch` agent no longer gets notes it cannot act on.

### Features

* **hooks:** the SubagentStart context tells every Claude Code subagent how to wait for a long run: start it with `run_in_background` and its own deadline, then wait in the foreground with a `timeout 170` loop and the Bash tool's `timeout` at 200000, again until it ends, not by ending its turn; after 30 minutes in total, or behind a machine-wide lock, end the turn once and name the run's output file. A packet that says how to wait wins, and `disabled_rules: ["wait-form"]` turns the line off. Before, only a packet whose author expected a long wait carried the `route-subagents` wait line; a worker that met one anyway ended its turn on it, which woke the launching agent at every stop and let the worker's 5-minute prompt cache expire. The line is about 430 characters, and a test keeps its loop identical to the packet line. Codex gets no line: the norm was measured on Claude Code's Bash tool only ([e464843](https://github.com/Muratovnik/assay/commit/e4648436ad5236c587b60b7e3b3dad0af2934483), [b98a558](https://github.com/Muratovnik/assay/commit/b98a5588e94037f572e0dec88d5c72d1b44f773b))

### Bug Fixes

* **hooks:** Claude Code's built-in `web-fetch` agent gets neither the skill note nor the fetch note. It has `WebFetch` alone, so it can load no skill and has no shell to download a page, and its prompt takes any refused fetch for a permanent failure: the research refusal cost it the page, which then had to be read again by the agent that launched it ([5dc58ab](https://github.com/Muratovnik/assay/commit/5dc58abfa3d39c72c8d3b602ca1b113a65adf01b))

## [0.48.0](https://github.com/Muratovnik/assay/compare/v0.47.0...v0.48.0) (2026-11-21)

Interface checks run where the defects live. A product's measurement matrix names
the widths, states, data and visible scrollbars every rendered change is measured
in, and a helper walks it. A user's remark on a delivered interface is taken by
its kind, an interface packet carries a check block to fill in, and every
interface change other than a wording edit is reviewed by a launch that did not
make it before users see it.

### Features

* **ui-delivery:** a product keeps one short measurement matrix file: its supported widths, its states with the steps that enter each from a fresh load, worst-case data, and a browser launch that shows scrollbars. A rendered change is measured in every cell, one width and one state, and a state that cannot be entered is unmeasured, not passed; interface work in a project without the file starts by writing it. The Playwright helper `matrix.mjs` reads the file, refuses a launch that hides scrollbars and runs the product's own measurements in each cell after a fresh load. In one product the defects users reported lived in open panels and menus, a table view, a window near the end of its span, real long names and under scrollbars that headless Chromium hides, while the checks measured the default screen; on a synthetic holdout the state sweep found both open-state faults that a default-state check missed ([9d501b8](https://github.com/Muratovnik/assay/commit/9d501b88b477e2fc09b65fa40bc6dc0debd1c5ea))

### Bug Fixes

* **ui-delivery:** the layout helper's `measureText` sets `clipped.ellipsis`, `clipped.nowrap` and `clipped.lineClamp` only on text a box actually cuts, beside `clipped.overflow`; `measureText(page, { ..., declared: true })` adds the styles in effect, cut or not, as `declared`. Before, the flags were set whenever the style was in effect: on one product's live screens 110 of 127 elements in open states were flagged with nothing cut ([34ce8d1](https://github.com/Muratovnik/assay/commit/34ce8d148502570015bf9d91b3f05789c9f98bab))

### Documentation

* **route-subagents:** a packet for interface work fills in a `UI check:` block, one line each for the `ui-delivery` procedures the work needs, the product's measurement matrix, and the defect class with the consumers it reaches, so a missing item shows at a glance. It replaces the paragraphs that asked for the same items in prose ([cd45503](https://github.com/Muratovnik/assay/commit/cd45503d9c987bee53970460c7a4a9831e3a017a))
* **ui-delivery:** before users see any interface change other than a wording edit (an install, a release, a build for checking), a separate contrarian pass runs on the exact tested artifact, and with delegation authorized a non-author reviewer runs it. Before, the pass was asked for only at a cross-screen milestone; in one project seven installs in a row reached the user without a rendered review and 47 remarks followed ([c350b98](https://github.com/Muratovnik/assay/commit/c350b988f648449cdb8136261539462ac155dc3d))
* **route-subagents:** the review of an interface change states the same condition: a launch that did not make the rendered change reviews it before users see any change other than a wording edit ([341fb50](https://github.com/Muratovnik/assay/commit/341fb50e773ca61e2ce3bfe44d8a50ad65db5115))
* **ui-delivery:** a user's remark on a delivered interface is taken by its kind. Against a written rule: find the property, state or data the check missed and fix the check before the spot. Regression: a test that fails on the revision the user saw. New requirement: propose the rule, show its consequence on real data and make it a check only after the user confirms it. The remark's record starts with `rule:`, `regression:` or `requirement:`, and the class closure that was step 5 of the finish moved there unchanged. In one product 42 of 94 remarks broke a written rule, 9 were regressions and 43 asked for something no rule said ([c7e6982](https://github.com/Muratovnik/assay/commit/c7e698218fef67defad4caf416d71cdb8646247e))

## [0.47.0](https://github.com/Muratovnik/assay/compare/v0.46.0...v0.47.0) (2026-11-20)

A subagent packet states the premises its work stands on, each with its source,
and a review challenges them first. `route-report` pairs more reviews with the
work they judged and reads more verdicts, and the hooks check less on turns that
only relay a report or a message.

### Features

* **route-subagents:** a packet states the premises its work stands on, such as what the product or component is for, which behaviour is intended or what an earlier step established, each with a file and line or marked `inferred`. A review packet repeats them and asks, as the review's first item, which are wrong, unsupported by their source or only inferred. A worker does not question the facts its packet gives, so a wrong one is copied into the work and into every later packet: in one project a wrong statement of the product's purpose went into 11 packets. The packet template has a line for the premises ([528eacf](https://github.com/Muratovnik/assay/commit/528eacfcc7885ce84b6d5ee7510e0225c66a512e))

### Bug Fixes

* **hooks:** a Claude Code session's turn opened only by a task notification, a subagent's hand-back or a message from another session or agent gets no branch-check note at its `Stop`. Such a turn mostly passes on a report, and a claim it restates is the report's; before, a turn that restated a worker's claim drew the note as if the claim were the session's own. A message from another session or agent now gets a short skill-check line that says to decide again which skills apply if it brings a task, instead of the full list it got before. The owner's turns, a turn whose opening includes the owner's prompt, a notification that arrives while the turn is still running and a subagent's final stop are checked as before ([a7da2a2](https://github.com/Muratovnik/assay/commit/a7da2a2d58f40d18640adf8f4698dba9b75758e8))
* **hooks:** the Claude Code skill gate starts a new turn at a subagent's hand-back or another session's message that arrives after the previous turn ended, as it already did at a task notification. The reply to such a message is no longer held to a skill the previous turn announced and did not load; it is held to what it announces itself. A relayed message that arrives while tools are still running stays part of that turn ([866b440](https://github.com/Muratovnik/assay/commit/866b4408afe64735a9cb2f21cf74fa5a934e8e4f))
* **route-subagents:** a background worker in Claude Code waits for a long run inside its own turn. The packet line to copy runs `timeout 170 bash -c 'until <the run has ended>; do sleep 5; done'` with the tool's `timeout` set to 200000 and repeats it until the run ends; after 30 minutes of waiting in total, or when the run is queued behind a machine-wide lock, the worker ends its turn once and names the run's output file. Before, the guide had the worker end its turn while its command or a Monitor ran, and suggested re-arming a Monitor to keep the prompt cache warm; each such stop and each Monitor expiry costs the parent a full turn, and in one measured window 10 workers re-armed 859 times. In a probe on Claude Code 2.1.328 three such loops in a row returned inside the worker's turn and the parent got no notification in nine minutes. The 30 minutes come from cache prices, not from a measurement: at a cache-read multiplier of 0.1 about 12 loops, some 35 minutes, cost what one rewrite of the worker's context does. A Monitor stays for a worker that acts on each event, such as stopping a run at its first failure ([641eb37](https://github.com/Muratovnik/assay/commit/641eb375ab0a73f76d61e39136c784200dea4a0b))
* **route-subagents:** `benchmark_router.py`, `benchmark_mcp.py`, `launch_preflight.py` and `routing_hook.py` no longer write a `route_evidence/__pycache__` directory into the skill's directory, which is a source checkout or an installed copy. Before, a run started with a plain `python`, as the documented command lines and agents' own calls do, left one there; the scripts now turn bytecode writing off themselves, so no command line needs `-B` ([55dc1f4](https://github.com/Muratovnik/assay/commit/55dc1f4ec1f990e9f009ea1a84304c080cdc78cb))
* **route-subagents:** `route-report` also pairs a review with the launch whose work it judged through commits. A launch's own commits are the commit IDs its hand-backs name that no earlier request to it named, so a base or a target it was given is not its work. The review pairs with the one launch that reported, no later than the review, a commit the review names: the commits on its `REVIEWED` line or, when that line has none and no launch name on it resolves, those in its report and the requests it received. A commit two launches reported pairs with neither and is listed, and the totals count the reviews paired by a commit. Before, only a launch name on the `REVIEWED` line paired a review; reviewers mostly name commits there or write no such line, so most reviews had no subject and most launches looked unreviewed ([6fe44b1](https://github.com/Muratovnik/assay/commit/6fe44b14dcfaa074303d3b75ecf334961ba9b030))
* **route-subagents:** `route-report` reads the verdict a review states in Markdown or in `independent-audit`'s words. A `Verdict:` line, or the line under a bare `Verdict` heading, gives the word it opens with when Markdown or punctuation ends that word, as in `**Verdict: rethink** — the approach cannot hold the contract.` The audit's `PASS` and `PASS WITH NON-BLOCKING FINDINGS` count as `ship` and its `INCONCLUSIVE` as `inconclusive`. Its `FAIL` leaves `fix-first` or `rethink` to the reviewer, so it counts as a rejection of its own, `fail`, unless another line names which, and it counts as rework in repair chains. Two different verdicts, a word that runs on into its sentence and a word neither vocabulary defines stay unread. Before, only a line whose whole value was one of the contract's four words counted, so most reviews counted as unrecognized or without a verdict line. Which reports outside a review class count as reviews is unchanged ([a6aff7d](https://github.com/Muratovnik/assay/commit/a6aff7d1ece3f94670c84045e4e4afc22132caea))

### Documentation

* **skills:** a `route-subagents` review packet also asks which of the judged work's conclusions rest on a premise that fails, not only which premises are wrong ([7c033ae](https://github.com/Muratovnik/assay/commit/7c033aefe0560b871f1ade61a328182efb2e96db))
* **skills:** in a `route-subagents` review of an interface change, a product rule the reviewer judges by, such as a line of the project's design document, is a premise: the packet gives its source, the owner's decision or `written by an agent, not confirmed by the owner`. Conformance to an unconfirmed rule does not close an owner's remark; the reviewer returns the conflict to the owner as a question. In one project four remarks closed on such a rule came back from the owner ([bea809d](https://github.com/Muratovnik/assay/commit/bea809d8d3cc0beec8e2ce9231e64f62561765f0))


## [0.46.0](https://github.com/Muratovnik/assay/compare/v0.45.0...v0.46.0) (2026-11-16)

`route-subagents` names each child by the subject of its task instead of the next
word of a fixed list, and `route-report` reads a name of several words.

### Features

* **route-subagents:** each child is named by the subject of its task in one to three words, unique in the session, such as `parser errors`; when two tasks share a subject, the name adds the aspect that tells them apart. A name holds no comma and no dash set off by spaces. Before, a child took the next word of a sixteen-word list and a number after the last (`alfi2`, `alfi7`): the words said nothing about the task, look-alike words read as related work, and the count was kept from memory, so in one session of 37 named launches nine names were wrong. A reviewer or a replacement takes a name of its own and a child resumed for a correction keeps its name. The session reminder and the Claude Code and Codex references show the new form. `route-report` reads the name up to the dash that opens the label's purpose, so two subjects that share a first word stay apart and a `REVIEWED` line with a longer name finds its launch; a label without that dash still gives its first word, as older transcripts need. The rule follows the owner's decision; its effect on naming has not been measured in live sessions ([595a9bb](https://github.com/Muratovnik/assay/commit/595a9bbeb7f822b25bea398188fda3f73f6729d6))

## [0.45.0](https://github.com/Muratovnik/assay/compare/v0.44.1...v0.45.0) (2026-11-11)

`route-subagents` says what the primary does when a subscription or rate limit stops
a worker, and `tools/check.py --all` reports each gate when it finishes instead of
all of them at the end.

### Features

* **check:** `tools/check.py --all` prints each gate's line as soon as that gate finishes, so output redirected to a file or a pipe shows progress during the run; before, every line arrived at the end. The lines of the three test suites name how many tests ran and how many were skipped, as in `PASS (36 tests, 1 skipped)`. A suite that ran no tests, or whose count cannot be read, fails with `FAIL (no tests ran)` even on exit code 0. The closing summary and the exit code are unchanged ([d9605ee](https://github.com/Muratovnik/assay/commit/d9605eee4e7a34865342c3359ff33ad9d37ebed5))

### Documentation

* **route-subagents:** a worker stopped by a subscription or rate limit keeps its context, so the primary continues that worker once with its scope unchanged instead of redoing its packet itself or starting a replacement; if the limit still stands, it tells the user when the limit resets and leaves the packet until then. The skill points to this rule when a limit stops a worker, not only when routing fails. The rule rests on two incidents in which the primary redid a stopped worker's packet; its effect has not been measured ([d237f08](https://github.com/Muratovnik/assay/commit/d237f08ac2cf6746da959b0cec2c854dc370b139), [5cbd61d](https://github.com/Muratovnik/assay/commit/5cbd61d6e7cb241e0842a0f9523b4e3da30ed303))

## [0.44.1](https://github.com/Muratovnik/assay/compare/v0.44.0...v0.44.1) (2026-11-10)

The hooks hold and prompt less where nothing was wrong. The source check ties a
"read in full" claim to the files its own sentence names, a subagent waiting for its
own background run is checked at its final stop only, and two notes that went by a
file's name now look at the repository that holds the file and at the loaded skill.

### Bug Fixes

* **hooks:** the source check compares a "read in full" claim with the files its own sentence names, not with every partly read file named on the line, and a bare name no longer matches inside a longer one (`common.md` in `batch-common.md`). The claim reaches the files of a comma list before or after it, a parenthesis that holds only file names, the first cell of its table row that names a file and a Markdown link's target; a list goes on past a name that looks like a file but has no `Read` in the transcript. A line range counts only when it directly follows the name, as in `parser.py:120-380` or `parser.py lines 1–400`, so a line number cited elsewhere in the sentence leaves the claim on the whole file. Replayed over one owner's holds of two weeks, 15 of 24 no longer fire and each of those was false. The cost is that a claim whose file is named in another clause or sentence, as in "I opened `parser.py`, and read it in full", is not checked ([3a54922](https://github.com/Muratovnik/assay/commit/3a549220daaab19da2312256b9e580197a08affb), [96025c5](https://github.com/Muratovnik/assay/commit/96025c5db320e8c1deed1b7e4929bb4116b72d56), [b9a95a1](https://github.com/Muratovnik/assay/commit/b9a95a17bc286832c749c1b9889eec2c09ba3ade))
* **hooks:** a subagent that ends its turn while a background launch of its current packet has not reported is waiting, so the stop checks no longer run at that stop; before, every wait was checked like a final answer and the same line was quoted at each one. A launch is a `run_in_background` call or a command Claude Code moved to the background, and it ends with its task notification or with a `TaskStop` or `KillShell` call that names it. The final stop and the hand-back hold are checked as before, and so is a stop whose transcript cannot be read or whose wait is on something else, such as a Monitor ([a429633](https://github.com/Muratovnik/assay/commit/a4296331f79ef0c4c3d789e1b9e012ccac1441b2), [8ae69f3](https://github.com/Muratovnik/assay/commit/8ae69f3ea37bd75a9950004ef35da327872fbae6))
* **hooks:** the mid-turn note that names `skill-evaluation` no longer appears for a skill a product ships in its own repository, such as `server/skill/<name>/SKILL.md`: the file gives no sign when the nearest directory above it that holds `.git` or a plugin manifest holds `.git` and no manifest. A skill in any plugin still gets the note, whatever the plugin's name; a project-local skill in a repository that is not a plugin gets none ([9955444](https://github.com/Muratovnik/assay/commit/99554442b6c2ba0fd4704cfe8ecaeb85c494c304))
* **hooks:** the report check asks a plan for its `What already exists` section only when the agent has loaded `implementation-planning` since the latest compaction. A file merely named like a plan, such as a table of review verdicts written to `plans.md`, is no longer held for it; a plan written without the skill is not asked for the section either ([c3c54c8](https://github.com/Muratovnik/assay/commit/c3c54c88168effb5221309c4d1147a00f3feada9))

## [0.44.0](https://github.com/Muratovnik/assay/compare/v0.43.1...v0.44.0) (2026-11-10)

A route table can now be reviewed against what its launches did. `route-report`
reads Claude Code subagent transcripts and counts, for each class, its launches,
tokens and the verdicts of the reviews that judged its work. Acceptance reviews end
in three lines that make those verdicts countable, and the FrontierCode source reads
the 2.0 leaderboard.

### Features

* **route-subagents:** `benchmark_router.py route-report --since … --review-class <class>` reads Claude Code subagent transcripts and reports, for each route class and requested pair, the launches, tool calls, minutes and the child's own tokens by kind, with advisor calls kept apart. It also gives the share of launches a review judged, the verdicts of first and follow-up reviews, and the repair chains that hold two or more failed reviews. A review is one delivered report, so a reviewer reused for a repair gives one review per round, and a hand-back the client refused is not counted. Only the lines of the verdict contract are read, never prose. `--prices FILE` adds an API list-price equivalent, which is not subscription quota and models no tiered or long-context prices. The command makes no network request and writes nothing but its JSON output ([62170eb](https://github.com/Muratovnik/assay/commit/62170ebb756235b0d164efa8de645296c15a1eac), [4c433ae](https://github.com/Muratovnik/assay/commit/4c433ae8f4bd82715ba4015dbbbc27b678c58639), [f45b3bf](https://github.com/Muratovnik/assay/commit/f45b3bfe6853a03a57ff81238f54410f5b24904a), [e86b2ac](https://github.com/Muratovnik/assay/commit/e86b2aca199fd0280f975ad36e0babeba3346753))

### Bug Fixes

* **route-subagents:** the FrontierCode source reads the 2.0 leaderboard: every model at every effort level of the "All reasoning levels" view, with the effort split from the model name, the harness taken from its column, and pass and flag rates kept as published context. Its single task set is the primary source for both `implementation` and `hard-implementation`. A changed layout, a table that stays the same after the view switch, a capture that misses a published model, and a 1.1 cache or import are refused instead of guessed ([b590524](https://github.com/Muratovnik/assay/commit/b5905241a7be100cb6aecc3dc82e02edb534c339))

### Documentation

* **route-subagents:** an acceptance review ends with the lines `VERDICT: ship | fix-first | rethink | inconclusive`, `REVIEWED:` naming the launches whose work it judged and, in a review of a repair, `FOLLOWS:` naming the earlier review, which is the reviewer's own name when it is reused. The packet asks for these lines, because the reviewer does not read the skill. In one owner's week 13 of 68 reviews carried no verdict line ([562b6ab](https://github.com/Muratovnik/assay/commit/562b6ab8739137a2c3d1c17bffd136b0fcf1a997), [311d8cc](https://github.com/Muratovnik/assay/commit/311d8ccef677bd94ee36663d7fae80edfad2751b))
* **route-subagents:** a second failed review of one objective is a decision point. Before a third repair the primary compares the two reviews, and re-plans or takes the choice to the user when the second names defects the repair introduced or the same class of defect in places the first did not reach. In the same week four repair chains reached a second failed review ([562b6ab](https://github.com/Muratovnik/assay/commit/562b6ab8739137a2c3d1c17bffd136b0fcf1a997))
* **route-subagents:** a packet that changes a shared component or a layout rule lists its consumers and asks the worker to compare the base with the result across the variants a reviewer will try, with a test that fails on the base. In the same week 12 of 21 failed first reviews rested on a defect the worker's own check could not see ([562b6ab](https://github.com/Muratovnik/assay/commit/562b6ab8739137a2c3d1c17bffd136b0fcf1a997), [311d8cc](https://github.com/Muratovnik/assay/commit/311d8ccef677bd94ee36663d7fae80edfad2751b))

## [0.43.1](https://github.com/Muratovnik/assay/compare/v0.43.0...v0.43.1) (2026-11-07)

Three guides gain a rule behind a recurring mistake: a retrospective counts an error
event rather than every match of its text, a browser check accounts for the scrollbars
headless Chromium hides, and a pilot's executor neither installs software nor runs Git.

### Documentation

* **retrospective:** a refusal or an error is counted from the tool result marked as an error on the call in question, once per record id, because a marker string also matches reads and quotes of files that contain the same text; each count is checked against a sample of about ten of its records before it goes into a proposal ([42ac0e3](https://github.com/Muratovnik/assay/commit/42ac0e3bcc967850b9bed17b16dee3778afecff2))
* **ui-delivery:** Playwright starts headless Chromium with `--hide-scrollbars`, so a classic scrollbar is neither painted nor given width; a question about overflow or scrolling is captured once more with `ignoreDefaultArgs: ['--hide-scrollbars']` before concluding that a scrollbar is absent ([42ac0e3](https://github.com/Muratovnik/assay/commit/42ac0e3bcc967850b9bed17b16dee3778afecff2))
* **skill-evaluation:** an executor that runs with a shell in a paired pilot installs no packages or browsers and runs no `git`, which its packet states and its tool permissions deny, and each run's working directory stays in the project's ignored scratch directory ([42ac0e3](https://github.com/Muratovnik/assay/commit/42ac0e3bcc967850b9bed17b16dee3778afecff2))

## [0.43.0](https://github.com/Muratovnik/assay/compare/v0.42.1...v0.43.0) (2026-11-06)

Interface work now checks alignment by measuring it instead of looking at a
screenshot. After a change that affects rendering, `ui-delivery` measures text edges,
a control against its label, wrapping, clipping and the focus ring at each supported
width, sends a named symptom to the procedure that owns it and closes a defect class
on every consumer of the shared owner, not only where it was reported.
`route-subagents` carries this into delegated work: a packet names those procedures
and quotes the complaint, and a delegated review goes to a launch that did not make
the change. Every subagent is also told at its start to report in English within
the return budget, so its report costs the launching agent less to read.

### Features

* **ui-delivery:** after a rendering change, alignment is measured at each supported width and affected state instead of judged from a screenshot: text of one role shares an edge within 1 px, a control shares the center of its label's first line, text wraps only where the layout means it to, and a button-like control shows a focus ring from the keyboard but not after a pointer choice. The Playwright helper `assets/playwright/layout.mjs` (`measureText`, `compareEdges`, `compareRow`, `indicatorStyle`, `indicatorDiff`) takes these measurements. A symptom named in the routing table, such as a ring left after a click or a list that blinks on refresh, opens its owning procedure; the frames between correct endpoints are inspected when a change touches loading, refresh, hover, scrolling, a switch or a disclosure; a default repeated as a badge on nearly every row gives way to showing the exceptions; and a visual repair finishes by checking every consumer of the shared owner. Evaluator cases RR1-RR3 add three rendered screens with a browser oracle ([6da34b7](https://github.com/Muratovnik/assay/commit/6da34b74bdd2abcdefdd026d1d776c9d87b3f09b), [f9e303d](https://github.com/Muratovnik/assay/commit/f9e303d3057c5acdc4698a9a47ce012729ed8bfd), [3b47ab0](https://github.com/Muratovnik/assay/commit/3b47ab0802b10c9ec97282c349600bdd0f9de0b5))
* **route-subagents:** a packet that changes a rendered interface names the `ui-delivery` procedures its task and the complaint's symptoms select, quotes the complaint in the owner's words and asks for measured values and the consumers the defect class reaches. A delegated review of such a change goes to a launch that did not make it, looks for the same defect classes beyond the owner's remarks and gets its measurements as receipts bound to the reviewed snapshot or from a separate measuring launch, since a reviewer starts no browser. Packets without an interface are unchanged ([adf6673](https://github.com/Muratovnik/assay/commit/adf667380e6b969b8a07dd941abcafd9e86c9f71))
* **hooks:** at `SubagentStart`, in Claude Code and Codex, a subagent is told to write its report to the agent that launched it in English, even when its other instructions name a reply language, and to keep the final message within about 1,500 tokens, the budget `route-subagents` asks a packet to state, without dropping a finding, evidence pointer, check or unresolved issue. What it delivers for people keeps its readers' language, and a packet that names another language, budget or exact output format wins. In one owner's sessions with Russian set as the reply language, 113 of 387 reports on English packets that named no language came back in Russian, against 6 of 82 when the packet asked for English, and 14 of 591 packets stated the budget. `disabled_rules: ["report-form"]` turns it off ([8750d91](https://github.com/Muratovnik/assay/commit/8750d9159ad5f37d0b2672e0fcae86fa987dffd6))

## [0.42.1](https://github.com/Muratovnik/assay/compare/v0.42.0...v0.42.1) (2026-11-05)

A question to the owner that can already leave things as they are is no longer refused
on its first call by the `critical-discussion` check, and the guides gain the small rules
behind recurring mistakes: how to name a worker's detail file so Claude Code keeps it,
what a conclusion about code behavior and a conclusion that something is unused rest on,
and how to update the Claude Code plugin.

### Bug Fixes

* **hooks:** an `AskUserQuestion` call gives the `midturn-critical-discussion` row no sign when every question can leave things as they are: a multi-select question, or an option labelled so in English or Russian, such as `Keep`, `Later` or `Не менять`. Of 10 refusals over four days none changed what the owner chose and each cost about two more requests. The match reads only the label, and a miss refuses as before ([5144683](https://github.com/Muratovnik/assay/commit/514468389c474d3442d9302cf8be62a2d3f370a5))

### Documentation

* **route-subagents:** a worker's detail file is named for its content, because Claude Code refuses a subagent's write to a file whose name starts with `REPORT`, `SUMMARY`, `FINDINGS` or `ANALYSIS` ([527ff9b](https://github.com/Muratovnik/assay/commit/527ff9bf8718c23ff8de42acc1b121a1fc1c5887))
* **evidence-research:** a conclusion about how code behaves rests on the raw file, not on a fetch tool's summary ([086601a](https://github.com/Muratovnik/assay/commit/086601a483142ff1c3064167c2d5a853f8bdd332))
* **evidence-research:** a control that must vouch for a narrowed search lies outside that scope, and a conclusion that something is unused comes from a search that does not honour ignore rules ([eb6a205](https://github.com/Muratovnik/assay/commit/eb6a205bcc437315bf61568ad8b1ead772f04910))
* **install:** describe updating the Claude Code plugin through its marketplace and raising `CLAUDE_CODE_PLUGIN_GIT_TIMEOUT_MS` when a clone times out, in all three languages ([bb1a159](https://github.com/Muratovnik/assay/commit/bb1a15963e3e9f1fd09db1e1e2c41b9b3835e39b), [7589ad3](https://github.com/Muratovnik/assay/commit/7589ad3ded64a6290815fb48770cc3a1ba363c84))

## [0.42.0](https://github.com/Muratovnik/assay/compare/v0.41.1...v0.42.0) (2026-11-05)

A stop check that continues a Claude Code turn now also shows the person one line. Its
note goes to the model, so all a person saw until now was the short reply it led to,
with no sign of why the turn went on. The line names the check, such as `Assay: skill
gate sent Claude a note.`, and does not say what came of it. The notes themselves and
what the model reads are unchanged.

### Features

* **hooks:** the skill gate and the source, branch and report checks return `systemMessage` beside the note when they continue a stop, and a note that joins two checks names both. A refused hand-back adds no line, since the retry delivers the report ([78fb649](https://github.com/Muratovnik/assay/commit/78fb64953bed11b2e0a2725aba85df66b70ad9c3), [7d957ea](https://github.com/Muratovnik/assay/commit/7d957ea643fc7856758cf61decf10e5541cf83d0))

### Documentation

* **route-subagents:** say that the 37 % of worker tool output counts file reads through the shell whatever their target, and that about 18 % of that class was logs and results ([e0522bf](https://github.com/Muratovnik/assay/commit/e0522bf6f7eaeb5dd3ad113b83528cd36b8fb3df))

## [0.41.1](https://github.com/Muratovnik/assay/compare/v0.41.0...v0.41.1) (2026-11-04)

The Claude Code hook that runs before every tool call answers at once, before it loads
its checks or opens its stores, when the call is one no check reads: a search, an MCP
tool, a read of an ordinary file, or a shell command that neither fetches a page nor
reruns a script or test. That is most tool calls, and each of them now costs about as
much as starting the interpreter. Every note, refusal and record the hook made before
it still makes.

### Performance Improvements

* **hooks:** a Claude tool call that no check answers or records gets its empty reply before the hook loads its rules, routing modules and stores. The decision uses the same predicates as the checks, which now live in one light module. A reading role, a subagent call whose role is unknown, a launch, a skill load, a fetch, a search, a question to the owner, a write the mid-turn check reads and a shell command that fetches or reruns a scenario still take the full path, as does every Codex event. On the remaining Claude tool calls without a reply the hook no longer opens a store transaction, and the session's own calls skip the reading-role lookup, which could never find a record. On Windows under load such a call took about 70 ms instead of 200 ms. A broken hook configuration is now reported on the other events rather than on these calls ([4badf4f](https://github.com/Muratovnik/assay/commit/4badf4fc1f2ed46cddda3e601c283acfe48af48b))
* **hooks:** the command lines the client manifests run are read without argparse, whose help formatter loaded `shutil` and `locale` on every event ([13944c5](https://github.com/Muratovnik/assay/commit/13944c5152725eda1780388c1af0c00917fb765f))

## [0.41.0](https://github.com/Muratovnik/assay/compare/v0.40.2...v0.41.0) (2026-11-03)

A packet now tells a worker that waits for a long run how to wait. In Claude Code every
stop of a background worker that still has background work of its own costs the main
session a full turn, so the worker waits for the events it acts on, not for a stream of
progress lines, and hands back only when the work is done. A watch re-armed within the
worker's 5-minute prompt cache stays allowed while it costs less than letting the cache
expire.

### Features

* **route-subagents:** a packet for a worker that will wait for a long run says how it waits: for the run's end, whether success, failure or a deadline; with a stream only of the events it acts on; and with a hand-back only when the work is done. The Claude Code reference explains why each stop wakes the parent and when a keep-warm re-arm costs less than one wake at the end ([0e97534](https://github.com/Muratovnik/assay/commit/0e97534d5c3ac14c03ee853ac747cc338c07d072), [835e54e](https://github.com/Muratovnik/assay/commit/835e54e470b62f9b8f688b46529c33a35bb7725f))

## [0.40.2](https://github.com/Muratovnik/assay/compare/v0.40.1...v0.40.2) (2026-11-03)

The routing guard's Agent launch check stops loading the routing evidence service, so its
hook is much less likely to run past its 5 s limit and refuse a correct launch while
several agents are starting at once.

### Performance Improvements

* **hooks:** the Agent launch check reads its routing configuration through `route_evidence/pipeline_config.py` instead of importing the evidence service with its asyncio, HTTP and process-control modules. That import was the largest part of the call, about 0.15-0.25 s on an idle Windows machine and up to 3.5-4 s under CPU load, where the whole call passed the hook's 5 s timeout and the launch was refused ([3db947d](https://github.com/Muratovnik/assay/commit/3db947d009e2752cc27a1e40a05f90d8601ba151))

## [0.40.1](https://github.com/Muratovnik/assay/compare/v0.40.0...v0.40.1) (2026-11-02)

A worker's report of a test run now names how many tests ran, because a run that executes
nothing can still exit 0. A negative result from a probe or a search counts only with a
control. The branch checks stop asking for a skill reference because of a throwaway file in
a scratch directory.

### Bug Fixes

* **evidence-research:** a negative result from your own probe or search counts only with a control, the same probe on a case known to be positive ([09a8dc1](https://github.com/Muratovnik/assay/commit/09a8dc15beccee2c0e409cdcac991dbd909b8e67))
* **hooks:** a file written under a scratch directory gives no sign to the branch checks, by the same test the mid-turn note uses, now defined once in `hooks/runtime/scratch.py`; a file in a task worktree below `tmp/worktrees/<name>` still counts as part of a checkout ([5d69e06](https://github.com/Muratovnik/assay/commit/5d69e0688995250b8525388499b5b6c26c689d53))
* **route-subagents:** a worker's oracle for a test run gives the number of tests the runner reports for each named file or test, treats zero executed as a failed check whatever the exit code, and reads the exit code of the command itself rather than of a pipeline around it ([0a07be1](https://github.com/Muratovnik/assay/commit/0a07be1a86269c6dc8fc87ac387952e3f3e797bd))

## [0.40.0](https://github.com/Muratovnik/assay/compare/v0.39.0...v0.40.0) (2026-11-02)

Claude Code has taken a subagent's effort in the Agent call since 2.1.292, so routing
stops asking a declared host whether it can: the active tool schema answers, and
`routing_status` no longer names agent definitions as the route. The release also removes
code an audit found nothing reaches: hook registrations with no reader since 0.29.0, an
unused activation prerequisite, unreachable branches, and unused options and parameters.
The route table, every check with a consumer and the refusals of retired configuration
stay as they were. The DeepSWE cache entry is refetched once.

### ⚠ BREAKING CHANGES

* **routing:** the routing guard needs Claude Code 2.1.292 or later; on an older client update it or set `pipeline.explicit_routes` to `off`. `launch_preflight.py` no longer accepts `host`. The capability report drops `version_known`, reports `per_call_effort` as `null` and `effort_transport` as `inspect_exposed_tool_schema`. A leftover `assay-evidence-reviewer-*` or `assay-official-docs-researcher-*` definition no longer gets the reading-role hook boundary; delete it as the 0.28 upgrade steps describe ([4848acd](https://github.com/Muratovnik/assay/commit/4848acdbedc6a7551439ff231c0cca0f995f8fd1))
* **hooks:** `tools/assay.py plan --json` is schema 3 and no longer has `prerequisites`, and `plan` prints no `PREREQUISITE` lines. An explicitly activated skill no longer needs the Claude `skillOverrides` setting; no catalogued skill is explicit. `catalog_docs.py` and `eval_assets.py check` no longer take `--root`. `cli.py replay` refuses Claude's `PermissionDenied` and Codex's `PostToolUse` and `SubagentStop`, which are no longer registered. The activation fingerprint changes once, so a stored continuation suggestion is dropped ([98b1865](https://github.com/Muratovnik/assay/commit/98b186514aabf59cfd7031177be7e17099f0a36f))

### Bug Fixes

* **routing:** the launch preflight accepts an effort in the call whenever the tool schema exposes the field; it used to refuse one on an undeclared or IDE host while accepting a definition file there, and a schema without the field is still refused ([4848acd](https://github.com/Muratovnik/assay/commit/4848acdbedc6a7551439ff231c0cca0f995f8fd1))
* **routing:** a set `CLAUDE_CODE_SUBAGENT_EFFORT` leaves an inherited effort unresolved in the preflight, because Claude Code 2.1.316 replaces the parent's level with it and an older client ignores it; an unforced `CLAUDE_CODE_SUBAGENT_MODEL` no longer counts as a conflict with a call that names a model ([4848acd](https://github.com/Muratovnik/assay/commit/4848acdbedc6a7551439ff231c0cca0f995f8fd1))
* **routing:** a cache write retries for under a second when Windows refuses the rename for a moment, as it can while another process holds the file just written; this failed a real refresh and about one run in twelve of the affected tests, and a refusal that lasts is still raised ([7deac6f](https://github.com/Muratovnik/assay/commit/7deac6f78d98956e2d6c0cec6133bf62c5a6379f))
* **tools:** `catalog_docs.py` runs `check` from `main`, so the tests exercise the gate instead of a copy of its logic ([98b1865](https://github.com/Muratovnik/assay/commit/98b186514aabf59cfd7031177be7e17099f0a36f))
* **tools:** a test now covers the reproducer's refusal of equal good and bad controls ([2a21742](https://github.com/Muratovnik/assay/commit/2a21742ce152a80d51e942101ab3d83f7f0ff030))

### Documentation

* **routing:** name the launches an older client can still make and the boundary a leftover definition loses ([824ae64](https://github.com/Muratovnik/assay/commit/824ae64c79549f69b8d5ffb93c2cf97bcfc74393))

## [0.39.0](https://github.com/Muratovnik/assay/compare/v0.38.0...v0.39.0) (2026-11-02)

Skills no longer ask a report to list what was not checked and why: a gap is closed,
asked about or left out, and a line about one is kept only for a check that was tried
and failed or that cannot be known yet. In Claude Code the report check also waits for
a background task the turn started before asking for the table of checks. Both are
candidates: they follow counts over recorded sessions and a maintainer's corrections,
and no run has compared them with the previous behavior.

### Features

* **hooks:** in the main session the report check asks for nothing while a background command or agent launched in the turn still runs, since a stop made to wait for one is not the final message: 44 of 53 such notes in one owner's sessions came at such a stop, and the agent wrote its report twice. The edits made before the wait are still asked for afterwards, and a subagent that stops is asked at once. A subagent's packet check now mentions the table, so a report need not be written again for lacking it. The cost is that an agent ending the turn without waiting gets no request for the table ([0a2298f](https://github.com/Muratovnik/assay/commit/0a2298fc88fe815564ba897b3a61a18d424beab6))

### Bug Fixes

* **skills:** `code-change`, `critical-discussion`, `evidence-research`, `instruction-maintenance` and `retrospective` no longer ask for lists of what was not checked or for a reason written afterwards, which nobody can check. A check a call or two can run is run; a line about a gap is for one that was tried and failed, with the error, or that cannot be known yet, with what will settle it and the record that tracks it; any other gap is asked about with its cost or left out. The report check's note says the same. A request for coverage still gets coverage, so audits keep their coverage sections, and labels such as "from memory, not opened" stay. The risk is a gap left out that the reader needed; verified rows still say what ran ([6766c23](https://github.com/Muratovnik/assay/commit/6766c23d0cde59149ec54d99e1237eda72684567))

## [0.38.0](https://github.com/Muratovnik/assay/compare/v0.37.0...v0.38.0) (2026-11-01)

When a Claude Code check continues a finished turn and nothing needs changing, the
turn now closes on a few words saying the answer is unchanged, not on a line that
names what was read and says the work complies. This is a candidate: it follows
counts over recorded sessions, and no run has compared it with the previous text.

### Features

* **hooks:** the skill gate and the branch check say that finding nothing to change is a normal result, that a few words in the reply's language saying the answer is unchanged close the turn, and that nothing needs changing only to show the check had an effect; corrections that would change the user's code, conclusions or decisions are written as before. A subagent keeps the single line, since what it writes next may be all its parent receives, and the source check keeps its line, which corrects a false claim. ([df9ce46](https://github.com/Muratovnik/assay/commit/df9ce468ab030b0d96ed9667d7fbf7409d712305))

## [0.37.0](https://github.com/Muratovnik/assay/compare/v0.36.0...v0.37.0) (2026-11-01)

A report of checks now reads as a table in the reply's language, and each subagent
gets a short name a person can use to refer to it. Both follow a maintainer's
preference and are candidates: no run has compared them with the previous form, and
how a table or a label renders in a client's panel has not been checked.

### Features

* **code-change:** a reply reports its checks as a table `Status | Check | Result`, whatever their number, with verified rows first and labels in the reply's language. The Stop check accepts a label in a table's first cell as well as a labelled line, and its note no longer shows a literal English line, which replies in other languages copied ([c8c6e5c](https://github.com/Muratovnik/assay/commit/c8c6e5c61d1821df1ded30edf9591b33263f7a90))
* **route-subagents:** each child takes the next name from a fixed list, in launch order within the session, and the launch label carries it after the class with the child's purpose: `code: alfi — fix the parser`, or `code_alfi_parser_fix` in Codex. The name is a handle for one session and says nothing about ability, model or authority. The route check reads only the class, so it does not check the name ([ae76675](https://github.com/Muratovnik/assay/commit/ae76675c41c285a4c750ddc9851de5c3b6b9f864))

## [0.36.0](https://github.com/Muratovnik/assay/compare/v0.35.0...v0.36.0) (2026-11-01)

An answer now lists what its conclusion rests on instead of repeating a search
listing under a status line. A result the answer did not use takes at most one line
with the rest, and an unopened result that could change the conclusion is named with
why and what stays unconfirmed. These changes are candidates: they follow one
reported answer and counts over recorded runs, and none has been compared against the
previous text in a run of its own. One live Claude Code run confirmed that the new
note reaches the agent after a search; it says nothing about the effect on answers.

### Features

* **evidence-research:** sources are what the conclusion rests on, each with how it was read, and a snippet the answer uses stays listed and labelled. A result seen only in a search listing and not used needs no reason of its own: when the reader needs the search's reach, the rest take one line with their count and kind, which also meets a search tool's request to include its results. Before stopping, the unopened results are looked through for one that could change the conclusion: it is opened, or named with why and which conclusion stays unconfirmed. The answer says in a phrase why what was read is enough ([48ba808](https://github.com/Muratovnik/assay/commit/48ba80887679805d78b69cea18b29382267bd473))
* **hooks:** after the first `WebSearch` result of a request and agent, a Claude agent gets a note: search results are found, not read, and a request to include them is met by the sources the conclusion rests on, on the terms above. It keeps its own key, so a fetch in the same request keeps its note, and `disabled_rules: ["search-note"]` turns it off. Codex's hosted `WebSearch` is outside these hooks, so there only the skill text applies ([32a1bbd](https://github.com/Muratovnik/assay/commit/32a1bbd07e6189f2eadff1beb257e6000c3bdfe2))

### Bug Fixes

* **critical-discussion:** stating what was and was not examined now includes why; the clause lived only in the need-and-scope reference, which a turn can skip ([8024734](https://github.com/Muratovnik/assay/commit/80247341258fee8011b477c901a242a2d70da027))

## [0.35.0](https://github.com/Muratovnik/assay/compare/v0.34.0...v0.35.0) (2026-11-01)

Report lines, page downloads and mutation checks are now asked for only where
they carry information, a format the user set wins over the default answer
shape, and the code-change and test-writing descriptions now skip a precisely named
small edit. skill-evaluation asks that a hooked condition's workspace stay off the paths
the hooks treat as scratch and that a smoke show each hook class firing. These
changes are candidates: each follows a difference observed between paired runs
with and without the plugin, and none has yet been compared against the previous
text in a run of its own. The changed descriptions have not been run for discovery.

### Features

* **code-change:** after editing code, a `Verified: <check> [— <environment>] — after <change>` line per material check names the environment only when it differs from the user's or affects the conclusion, and `<change>` is the last code change the check ran after. A `Not verified:` line appears only for a gap that changes the reader's trust or next step, and none when the check the request named covers the change. A `Tests changed: <tests> — <why>` line names modified or removed tests. The reuse line is written only when a reuse decision was taken, and a new source file no longer asks for `Reuse: not applicable`. Labels follow the reply's language. The Claude report check drops its `report-reuse` row; the ID stays accepted in `disabled_rules` and does nothing ([b66cc66](https://github.com/Muratovnik/assay/commit/b66cc66b1b5d11992b6e9b047a1dafe1e1936710))
* **evidence-research:** a format or length the user set wins over the default **Answer / Evidence / Limits and next decision** shape, and over code-change's report lines; read state, limits, checks and gaps shrink to one phrase or a short line, and content that matters stays ([7cd794e](https://github.com/Muratovnik/assay/commit/7cd794e1aa59707da3465787620fdf87c51d38e9))
* **skills:** code-change skips an edit the request names exactly, with its check, when nothing needs diagnosing, such as a typo, a rename or a changed default; test-writing skips an update to an expected value the request names with its check. The skill-check cues say the same, and four discovery cases cover each skip and its boundary, a symptom whose cause must be found. Discovery has not been run ([f78c3b6](https://github.com/Muratovnik/assay/commit/f78c3b602763487bb9d035ab6b7cfdb81655c999))

### Bug Fixes

* **hooks:** the note after a `WebFetch` result still asks that a conclusion resting on the fetch summary say so, and asks for a shell download only when the conclusion depends on exact wording, a number, a table or code the summary may have distorted, or when the page is long; it names no download tool. evidence-research adds that a narrow fact quoted from one authoritative page needs no second retrieval, and its evidence reference says where to save a download and how to read it through a filter ([c56816b](https://github.com/Muratovnik/assay/commit/c56816bdcad41d4cc041b06b9495d114977962aa))
* **test-writing:** an own mutation check runs only when the failing run before the fix did not already show that the test detects the defect; otherwise one or two mutants run inside the test process rather than on a copy of the tree, any copy stays in the workspace's ignored scratch instead of the system temporary directory, and a refused harness command is named as a gap after one attempt ([d050333](https://github.com/Muratovnik/assay/commit/d05033306ceed7d061f47fd5ae9d692d40b34254))
* **technical-writing:** the snapshot-number rule covers every passage in the opened scope that describes the current state, procedure steps included: a number true now that is neither a maintained inventory, a fixed capacity nor a dated record is removed rather than re-verified, and a copyedit reports it instead ([1aae4e1](https://github.com/Muratovnik/assay/commit/1aae4e1c8559502c38e9da2524df3be547b5d0c8))

## [0.34.0](https://github.com/Muratovnik/assay/compare/v0.33.0...v0.34.0) (2026-10-29)

A Claude subagent that hands its report back through `SubagentHandback` now
meets the stop checks before the report is delivered, rather than at the stop,
where they could no longer change it. retrospective counts waste only with a
record of what was spent and asks each proposal what it could cost, and
`routing_status` follows a route table edited in a running session.

### Features

* **hooks:** on a Claude subagent's `SubagentHandback`, the skill gate and the source, branch and report checks run on the subagent's transcript with the report as the final message. When one has feedback, the first hand-back is refused with it; the reason says the report has not reached the parent, that the check's advice not to repeat the answer does not apply, and that the next hand-back goes through, which it always does. At most one refusal comes per subagent and request, none without the plugin data directory, and `disabled_rules: ["handback-hold"]` turns it off. After a delivered hand-back the stop checks stay silent. The hand-back hook gets 15 seconds, like `SubagentStop`, and a hand-back it cannot check in time goes through. In one owner's sessions the stop feedback was recorded as reaching the subagent after 21 of 148 stops that followed a hand-back; in five live runs on Claude Code 2.1.304 a subagent refused once handed back again ([db23814](https://github.com/Muratovnik/assay/commit/db23814f2ff82f3902a85decdbb00e8cd9f0ddb1))
* **retrospective:** waste is counted with a record of what was spent: a measured wait, a step repeated by hand, a fact found again, a model or effort that did not fit, cache misses and manual work a tool feature already does. Waiting, long sessions and many tool calls alone stay context, and a cost or quota claim needs an aggregate over the period's sessions. Each proposal names what it could cost in quality or safety, a gate is weakened only with evidence that it catches no real failures, and an accepted efficiency change is tracked by its measurement before and after, counting rework. In a paired pilot against 0.33.0 with the method loaded explicitly, the new text met 32 of 33 criteria against 29 ([72ca78c](https://github.com/Muratovnik/assay/commit/72ca78c98d94b0026376651ff5e82c9fae11b4b5))

### Performance Improvements

* **hooks:** a retried hand-back, or one in a session without the plugin data directory, skips the stop checks, since no refusal can follow ([1970d25](https://github.com/Muratovnik/assay/commit/1970d25c84de2a194633cb8e201b9fe35e46fd6a))

### Bug Fixes

* **route-subagents:** `routing_status` and `get_routing_context` reread the routing configuration, so a route table edited in a running session reaches the service as it already reached the launch hook. An invalid edit keeps the last valid policy and is reported under `configuration.error`; a file naming another client is refused ([2c0b071](https://github.com/Muratovnik/assay/commit/2c0b07142650ff27c6ea4da83be5d63be3d7021a))

## [0.33.0](https://github.com/Muratovnik/assay/compare/v0.32.3...v0.33.0) (2026-10-29)

A review that read nothing no longer counts as a clean one, and the Claude
reviewer profiles start without the caller's CLAUDE.md. ui-delivery gains checks
for composite widgets and for numbers repeated across a data screen. In a small
paired pilot the new ui-delivery text found the touch-cursor and Tab-stop
defects of a filterable menu that the previous text missed; the dashboard and
reviewer cases showed no difference.

### Features

* **route-subagents:** a review or audit that reports no finding names the files, diff hunks and receipts it read. With none named, or after a read that was blocked or failed, the assignment is `partial`, and `evidence-reviewer` returns `inconclusive` rather than `ship`. The review packet asks for that list. A live probe of `codex exec -s read-only` on Windows read files and ran `git`, but could not start `rg` from a WinGet link ([09d21e8](https://github.com/Muratovnik/assay/commit/09d21e85fabffc9e20601b2bd1840f01a8dd29ee))
* **profiles:** the Claude adapters of `evidence-reviewer` and `official-docs-researcher` set `omitClaudeMd: true` (Claude Code 2.1.271 or later, honoured for plugin agents), so a reviewer takes its contracts from the packet instead of the caller's user and project CLAUDE.md. Managed policy and the CLAUDE.md of a subdirectory whose files it reads still load. On Claude Code 2.1.304 a project agent with the field saw neither file, and the same agent without it saw both ([09d21e8](https://github.com/Muratovnik/assay/commit/09d21e85fabffc9e20601b2bd1840f01a8dd29ee))
* **ui-delivery:** a composite's role is chosen by what it promises; a screen reader's touch or virtual cursor does not follow an `aria-activedescendant` highlight, so that route is checked separately; leaving a composite counts its Tab stops; a submenu may preview on hover without taking focus; a chart users must read has a text route to its values. On a data screen a number shown in several places is checked against a value computed outside the display, a change has a direction, a tiny base or an incomplete period is shown neutrally, and the worst case is at least as noticeable as a healthy one ([51209f4](https://github.com/Muratovnik/assay/commit/51209f46660ebb2ff25396b7f1cce9c2f767b4f4))

### Bug Fixes

* **ui-delivery:** a helper taken out of the Tab order, such as a clear button, keeps its action reachable from the keyboard. In the pilot the first wording led the reviewer to suggest `tabindex="-1"` alone ([bb56127](https://github.com/Muratovnik/assay/commit/bb56127d9c23481f50481c40992ca11a6866db89))

## [0.32.3](https://github.com/Muratovnik/assay/compare/v0.32.2...v0.32.3) (2026-10-26)

### Bug Fixes

* **route-subagents:** a standing authorization to delegate in the user's own instructions that apply across projects now counts as authority, limited to the work its stated conditions describe; a project instruction still cannot grant it. The session reminder says "when the user authorizes subagents" instead of "requests", and eval cases O34-O35 cover the standing authorization and the repository-instruction control ([8cb7fcc](https://github.com/Muratovnik/assay/commit/8cb7fcc76a0957fdbd37e410e288a0a670836b32))

## [0.32.2](https://github.com/Muratovnik/assay/compare/v0.32.1...v0.32.2) (2026-10-22)

### Bug Fixes

* **route-subagents:** the session reminder shows the launch label form `<class>: <task>` instead of a class name from one route table, so a renamed table no longer gets an example with a class it lacks ([8fde00a](https://github.com/Muratovnik/assay/commit/8fde00a0d0d30855e8376ae8bbd8a1312a56a785))

## [0.32.1](https://github.com/Muratovnik/assay/compare/v0.32.0...v0.32.1) (2026-10-22)

### Bug Fixes

* **hooks:** the report check no longer asks again for an edit or a new file that an earlier message of the turn already reported with its line. A subagent's report or a task notification does not start a turn, so the check used to reach back to the owner's last prompt and repeat the request after every relayed message; in the live session where it repeated, 9 files were named before the fix and none after ([48d14e3](https://github.com/Muratovnik/assay/commit/48d14e3f8bac3901d06e604010842668f3af1e05))

## [0.32.0](https://github.com/Muratovnik/assay/compare/v0.31.0...v0.32.0) (2026-10-22)

Makes the hooks cheaper to run and quieter where they had nothing to say. A
hook starts in about half the time, a subagent's report or a task notification
gets one skill-check line instead of the full list, and a launch the routing
guard could not check is refused instead of running unrouted.

### Features

* **hooks:** the Claude manifest starts `python` in exec form, without Git Bash or shell quoting. The `Agent` and `Task` entry sets `onFailure: "block"` (Claude Code 2.1.295 or later), so a launch the guard could not check is refused; other tools go ahead as before. `SubagentStop` allows 15 seconds, because 33 of 1,018 live report checks passed 5 and were dropped ([df78da2](https://github.com/Muratovnik/assay/commit/df78da22f9cf89964f08c6c67ffc1e9101cbf298))
* **hooks:** a prompt that starts with `<task-notification>`, or carries `<agent-message` and `[Subagent hand-back]`, gets one line asking to decide again which skills apply if the report changes the task, and keeps the owner's last suggestion for a restore. Four of five full checks in 30 live sessions went to such prompts. A message from another session still gets the full check ([ed65d34](https://github.com/Muratovnik/assay/commit/ed65d34ff921e92ff96937f300041464c6b2f8bd))
* **hooks:** the first external fetch while evidence-research is not loaded is refused once, like an owner question without critical-discussion; the repeat passes. As a note it arrived with the source already read and was followed by a load in 4 of 14 live cases. Rule `midturn-evidence-research` ([3156df7](https://github.com/Muratovnik/assay/commit/3156df7e0b2b88e3e8317000afbfd2fad86f4a53))
* **route-subagents:** the assignment packet states a return budget, by default about 1,500 tokens with longer detail in a named file, and tells the worker to send long command output to a file. A dependent chain that prints long logs, or a batch of task-record updates, counts as context-heavy work for one worker ([a0b1e24](https://github.com/Muratovnik/assay/commit/a0b1e246a00a9e099023446284555fc127d9e505))

### Performance Improvements

* **hooks:** routing evidence and host observations load only where a launch or session start needs them. A synthetic `PreToolUse` on Windows takes 145-160 ms instead of 300-320 ms ([93089da](https://github.com/Muratovnik/assay/commit/93089da6d874c743cebf2a07196beb221d2a62d3))

### Bug Fixes

* **route-subagents:** route-candidates matches a harness by lexical identity, so `claude-code` finds "Claude Code", and prices a board that publishes only run totals as total per attempt when every priced row ran the same number of attempts ([f95c051](https://github.com/Muratovnik/assay/commit/f95c051f92047f9fb4f4ae53e15f5e54cff106b0))

## [0.31.0](https://github.com/Muratovnik/assay/compare/v0.30.0...v0.31.0) (2026-10-19)

Moves the hooks from "load the skill" to "apply its rule at the decision point".
A question to the owner waits for critical-discussion, a scenario rerun five
times points at the diagnostic reference, and a turn that changed code or wrote
a plan is held to the verification, reuse and existing-solution lines the skills
now ask for. The checks see that a line is missing, not whether it is right.

### Features

* **hooks:** an `AskUserQuestion` call while critical-discussion is not loaded is refused once with a note naming the need behind the choice, doing nothing, existing solutions and each option's basis; the repeated call passes. The row always takes the `deny` form because a note reaches the model only after the owner has answered. Rule `midturn-critical-discussion` ([b3cc40b](https://github.com/Muratovnik/assay/commit/b3cc40b8bee8693859b213feb50c83c21e28d037), [a1fe3a3](https://github.com/Muratovnik/assay/commit/a1fe3a3f251d26192999f51810af58eda1af9c3a))
* **hooks:** the fifth `Bash` or `PowerShell` run of the same script or test command since the owner's last message, while code-change's `references/diagnostic-reproducer.md` is unread since the latest compaction, gets one note pointing at that reference. Task notifications and compactions do not restart the count; results and exit codes are not read. Rule `rerun-diagnostic-reproducer` ([8e736e0](https://github.com/Muratovnik/assay/commit/8e736e0badff57fd46ec468480950421c5babab3), [9ca6a86](https://github.com/Muratovnik/assay/commit/9ca6a86d400d9e308bb9565d5b349e53b967ab60))
* **skills:** code-change asks for `Verified: <check> — <environment> — after <change>` and `Not verified: <what> — <why>` lines after editing code, and ui-delivery refers to them; the reuse line is written for every new source file, as `Reuse: not applicable — <why>` for project-specific code; implementation-planning asks a plan file for a `What already exists` section. Localized labels count ([dd36093](https://github.com/Muratovnik/assay/commit/dd3609372992373ede98c8898c7403b9c99f0c4e))
* **hooks:** at `Stop` and `SubagentStop`, a turn that edited code, created a source file or wrote a plan without the matching line continues once with one note listing each missing line; a shell edit is seen through the files the turn stages with `git add`. It joins a branch-check note in the same continuation. Rules `report-verification`, `report-reuse`, `plan-existing` ([e0d886d](https://github.com/Muratovnik/assay/commit/e0d886d2d49873604c98d5436a85fd0baf30ba3a))
* **critical-discussion:** the description and the skill check cue cover choosing between approaches and framing a request or decision, and the skip narrows from "plan" to "write a plan"; three discovery cases cover the change. Discovery has not been run ([3b143ec](https://github.com/Muratovnik/assay/commit/3b143ecdcff67926682fb4843b9540e8f1543ee1), [ae01c7e](https://github.com/Muratovnik/assay/commit/ae01c7ef2fd9674f3cf1cbd94db950e3770dd4b1))

### Bug Fixes

* **code-change:** verification scope says that behavior depending on the consumer's environment — operating system, installed build, user profile, host process or runtime version — is checked there, and a pass elsewhere is a reported gap ([7b7a361](https://github.com/Muratovnik/assay/commit/7b7a36134b38d83bc981832f075da6b510d4710d))

## [0.30.0](https://github.com/Muratovnik/assay/compare/v0.29.0...v0.30.0) (2026-10-19)

Finishes the routing cleanup of 0.29.0. Exempt agent types are a plain list,
the routing checklist at session start follows the configuration the launch
check uses, including the plugin binding, and a worker names the skills it
loaded on the first line of its report.

### ⚠ BREAKING CHANGES

* **routing:** `pipeline.unrouted_agents` takes only a list of agent types. The object form that mapped a type to `baseline`, `inherit` or a model was validated but never used after the advisor's removal; a configuration that still has it, an empty `{}` included, is refused and refuses launches with a message saying what to write instead, for example `[]` for `{}` ([fcd04d7](https://github.com/Muratovnik/assay/commit/fcd04d7c078b53d4c7e87401eacfa4fb3dbf0838))

### Features

* **hooks:** the routing checklist at session start appears whenever the hook resolves a routing configuration with a route table for its client, through `ASSAY_ROUTING_CONFIG` or the `routing.json` binding, instead of only when the variable is set. It now describes the route table — a task class at the start of the launch's description with exactly that class's model and effort — instead of the removed advisor. A retired or unreadable configuration keeps the checklist and adds why launches are refused; session start never fails over routing ([02d061e](https://github.com/Muratovnik/assay/commit/02d061e449ddc3f5f8fc3cf056adc8ba786afa9a), [d34c547](https://github.com/Muratovnik/assay/commit/d34c5472083b928575d0d3a3c0c84dc09bb87de5))

### Bug Fixes

* **route-subagents:** a packet tells its worker to name each Assay skill it loaded on the first line of the report, with an example such as Used `assay:code-change`, instead of pointing at an undefined `Assay:` line; an exact output format the packet fixes still takes precedence. In paired diagnostic runs on Haiku with identical packets, the example form named the loaded skills in 3 of 3 reports against 1 of 3 for the previous wording ([5d9e409](https://github.com/Muratovnik/assay/commit/5d9e4091b47f38c0c9fa918e49c114cc9f7137dd))

## [0.29.0](https://github.com/Muratovnik/assay/compare/v0.28.1...v0.29.0) (2026-10-19)

Assay drops the parts that stopped producing evidence: the frozen routing
advisor, the required routing mode, routing execution history and telemetry,
and the feedback recorder with the hook event log. The
route table and its launch check stay as they were, and so do the benchmark
evidence service, host observations and every other hook. Configurations and
bindings left in the old form are refused with a message naming the fix, never
skipped; the upgrade steps are in the route table reference.

### ⚠ BREAKING CHANGES

* **routing:** routing configuration schema 5 is required. A configuration that names an older schema or still carries the sections `advisor`, `policy`, `telemetry` or `task_evidence`, or the required-mode `pipeline` keys, is refused with one message listing every key to remove; `pipeline.mode` accepts only `evidence-only`, and there is no migration command ([8d93796](https://github.com/Muratovnik/assay/commit/8d93796cba96b46a098b98c42ab1861083700a4c))
* **routing:** the plugin's routing binding `routing-telemetry.json` is renamed to `routing.json` with the same `config` and `cache_dir`; a binding left under the old name refuses route-table launches until it is renamed, and `ASSAY_ROUTING_TELEMETRY_CONFIG` is refused while `ASSAY_ROUTING_CONFIG` is kept. Hooks doctor reports `routing_binding_found` and `routing_config_found` instead of `routing_telemetry_bound` ([8d93796](https://github.com/Muratovnik/assay/commit/8d93796cba96b46a098b98c42ab1861083700a4c))
* **routing:** the MCP tools `prepare_routing`, `get_advisor_input`, `complete_routing`, `get_routing_decision`, `authorize_routing_launch` and `record_routing_outcome` are removed, and `get_routing_context` no longer takes a task query; the router commands for advice, history, replay, telemetry and task evidence and `tools/assay.py claude-routes` are removed. Agent definitions that `claude-routes` generated are not deleted for you: remove them and their `.assay-routing-v2` manifest and lock as the upgrade steps describe ([8d93796](https://github.com/Muratovnik/assay/commit/8d93796cba96b46a098b98c42ab1861083700a4c), [b0da5a2](https://github.com/Muratovnik/assay/commit/b0da5a2b73f52e9be04deee94abba50a7a6c6922))
* **hooks:** the hook options `record_events`, `feedback_capture` and `feedback_trigger` are removed, and a hook configuration that still names one is refused with a message listing it; feedback records and hook events are no longer written, and the feedback commands and their doctor keys no longer exist. Route-table enforcement does not depend on these options ([6f2652f](https://github.com/Muratovnik/assay/commit/6f2652fec95d14f80305e1352d88e67607f1f135))

### Documentation

* **routing:** describe configuration schema 5, the `routing.json` binding, the doctor keys and the upgrade from 0.28 in the route table reference and the hooks guide, and remove the advisor, required-mode and telemetry prose from the references, the architecture overview and the installation guide in all three languages ([b0da5a2](https://github.com/Muratovnik/assay/commit/b0da5a2b73f52e9be04deee94abba50a7a6c6922))

## [0.28.1](https://github.com/Muratovnik/assay/compare/v0.28.0...v0.28.1) (2026-10-18)

### Bug Fixes

* **routing:** recognize Codex's namespaced `collaborationspawn_agent` tool name so native launches are checked against the configured class, model and effort instead of bypassing the route table. A recognized launch is denied when its configured routing binding is unreadable or invalid, and malformed launch input cannot bypass the check ([e69fc8f](https://github.com/Muratovnik/assay/commit/e69fc8f890014e339c3ac0ccb3b7a2b852ea09fd))

## [0.28.0](https://github.com/Muratovnik/assay/compare/v0.27.1...v0.28.0) (2026-10-17)

### Features

* **check:** the source check requires every file under `references/` and `examples/` to be linked from its skill's own SKILL.md, instead of accepting a file reached only through another reference, and a reference over 100 lines to open with a `## Contents` list that links its other second-level headings. Eight references in route-subagents, technical-writing and ui-delivery are now linked from their SKILL.md and 44 long references open with a contents list. Skill frontmatter rejects the reserved words claude and anthropic in a name and XML tags in a name or description ([e178c9c](https://github.com/Muratovnik/assay/commit/e178c9c91fb4e10882e77f339e3f271b9e6980c7))
* **install:** `plan`, `install-links` and `uninstall-links` take a repeatable `--kind skill|profile`, so the two profiles can be linked beside a client plugin that already supplies the skills; with `--kind profile` the skill link chain and the explicit-skill prerequisite do not apply. In Codex, which cannot take agent definitions from a plugin, this removes the second listed copy of every skill ([4f9fbdc](https://github.com/Muratovnik/assay/commit/4f9fbdc82fee8514a5898aaa0c295ddfee5bde68))

## [0.27.1](https://github.com/Muratovnik/assay/compare/v0.27.0...v0.27.1) (2026-10-17)

### Bug Fixes

* **check:** the hint check reads a description's "Use for" and "Use on" clause as its trigger part, as it already read "Use when", and the software-architecture hint names architecture. In paired first-turn runs on Sonnet from an empty directory, a question about a project's architecture loaded software-architecture in 3 of 3 runs in Russian and in English, against 2 of 3 before; a variable rename loaded it in none ([11a1459](https://github.com/Muratovnik/assay/commit/11a1459508b7b95608a1891a8c26842723af297c))
* **feedback:** the correction journal skips a leading block a client inserts before the request, such as an editor selection, and «вижу» counts as a correction only with a finding («вижу, что …») or a mention of the agent, so an observation that opens a new task no longer becomes a candidate ([1381118](https://github.com/Muratovnik/assay/commit/1381118b6884542e85a9ac9b0fec3bae727df0bc))

## [0.27.0](https://github.com/Muratovnik/assay/compare/v0.26.0...v0.27.0) (2026-10-17)

### Features

* **activation:** the critical-discussion hint names the judgment ("whether an idea, plan or tool is worth it or covers a need") instead of the topic, and the evidence-research description no longer claims gap assessment. In paired first-turn runs with the owner's full plugin set, a request to review which skills a library lacks loaded critical-discussion in 3 of 3 runs on Sonnet and on Opus, against 0 of 3 and 1 of 3 before; near-negative requests gained no false loads ([d5324a9](https://github.com/Muratovnik/assay/commit/d5324a9db40f3c7b78bfb1b57f7e0533418610a4))
* **check:** the source check fails a skill reference or example that no relative link reaches from its SKILL.md, a skill without `agents/openai.yaml` or without a row in any of the three README tables, and a skill hint that shares no key term with the trigger part of its description ([dae5d9e](https://github.com/Muratovnik/assay/commit/dae5d9e1c536941e69e6fc7e55761ec1f89c8233), [e52ad4d](https://github.com/Muratovnik/assay/commit/e52ad4d0e50d60a4544f5e83a6bc7b772e803800), [6b81a3d](https://github.com/Muratovnik/assay/commit/6b81a3db399062ae4c3e7e2db349df070be10f04))
* **code-change:** a confirmed defect gets a variant analysis branch that sweeps for its other occurrences, and a question about why something fails, with no repair requested, takes a read-only diagnostic entry that changes nothing ([0515b92](https://github.com/Muratovnik/assay/commit/0515b928eec250f9fb482f9be884a5e8e8b90894), [84bb4f7](https://github.com/Muratovnik/assay/commit/84bb4f7ce23bed29977472c2b3b1ec4bfe0569c5))
* **feedback:** the correction grammar of the feedback journal reads the first six sentences of a request and recognises many more Russian and English correction phrasings, still without a model call ([25fe138](https://github.com/Muratovnik/assay/commit/25fe1387d4ab905c6b42755f21ea17cf8d772faa))
* **hooks:** in Claude Code a tool call that shows the work of a skill the session has not loaded (an external fetch, a source, test, interface or documentation edit, a skill file edit) gets one note per skill and request naming the skill and the decision it governs. `skill_note_form = "deny"` refuses the first such call instead; each row turns off by its own ID in `disabled_rules`. Codex is not covered: its skill loads cannot yet be recognised reliably ([5bd66be](https://github.com/Muratovnik/assay/commit/5bd66bec4d804210beba4c58d1f894ba6daf675b))
* **instruction-maintenance:** add a method for editing, compressing, reviewing and extending agent instruction files without losing a rule's trigger, force, quantifiers, negations or identifiers; it reports a size target it cannot meet instead of dropping rules and routes a lesson to its layer. In paired runs on a dense instruction file it kept every probed qualifier where ordinary editing lost four or five, and it loaded on its own for three of four instruction-editing requests ([a81827f](https://github.com/Muratovnik/assay/commit/a81827fc6abf15af78b15df411c88183dd47dd07))

### Bug Fixes

* **hooks:** the skill check bound is raised so the check no longer exceeds it with the current skills, and a test keeps room for one more skill entry ([f95ac85](https://github.com/Muratovnik/assay/commit/f95ac851a4394aaeb5a2827f97226bfcf070765f))

## [0.26.0](https://github.com/Muratovnik/assay/compare/v0.25.0...v0.26.0) (2026-10-16)

### Features

* **critical-discussion:** add a discussion method that challenges an idea or tool instead of agreeing by default. It recovers the underlying need, treats an example as a sample of the system rather than its scope, compares the idea with doing nothing and with existing solutions, requires coverage and migration evidence before calling a part unnecessary, and changes its position only on new evidence. implementation-planning, research-driven-change and product-flow-mapping route idea-only discussion to it. Its evaluation corpus is not yet executed, so no model run supports the method yet ([39bdc9b](https://github.com/Muratovnik/assay/commit/39bdc9b2485a138cbdb9fb7cb77ff076273c2c4c))
* **hooks:** in Claude Code a turn that visibly meets the reading condition of a loaded skill's reference without reading it continues once, with one note naming each such reference. The signs are an edited `.vue` file (code-change's Vue structure), changed check configuration or `git mv` (effective quality checks), a reviewer launch (independent-audit's bounded review), a new plan file (implementation-planning's units), an edited interface file (ui-delivery's acceptance and visual judgment), documentation prose in Russian or Chinese (technical-writing's languages) and a claim that no solution exists or none qualifies (evidence-research's search and coverage). Each row turns off by its own ID in `disabled_rules`, and a disabled skill drops its rows ([660a9a0](https://github.com/Muratovnik/assay/commit/660a9a0d79370f14e5f70d6e917740877ebcaac7), [ee2ec0b](https://github.com/Muratovnik/assay/commit/ee2ec0b5f98b60bf5cb82c13b1a9594d42b19ed8))

## [0.25.0](https://github.com/Muratovnik/assay/compare/v0.24.0...v0.25.0) (2026-10-13)

### Features

* **hooks:** the skill check no longer asks for an `Assay:` line at the start of every reply and again at the end. The agent names each skill it starts applying once, as `assay:<name>` with its purpose, and stays quiet while the skills in use still fit; in Claude Code the check lists the skills the session already loaded. The Claude skill gate reads announcements and loads from the transcript, so a resumed, forked or compacted session keeps its loads, and its continuation keeps the answer already given instead of asking for a new one ([ca560cf](https://github.com/Muratovnik/assay/commit/ca560cf5f3c23defc4be56700e61efb68f7b403c))
* **hooks:** in Claude Code the first WebFetch result of a request gets a note that the result is a model's answer about the page, not its text, and that a conclusion resting on the page needs the downloaded text. A turn that says a file or URL was read in full continues once when the transcript shows the file read only in part or the URL opened only through WebFetch. `disabled_rules` turns them off separately as `fetch-note` and `read-claims` ([2ed9334](https://github.com/Muratovnik/assay/commit/2ed93340d86f147a7b77b13f34c05d66db581b24))

### Bug Fixes

* **hooks:** the skill check says that a missing tool does not make a skill inapplicable, so an agent without web tools no longer skips evidence-research and answers from memory ([18d26b6](https://github.com/Muratovnik/assay/commit/18d26b6f0ed1cb6a222fc433419e6d59df002716))
* **hooks:** a turn with no full-read claim stops the transcript scan at its start, so a stop in a long session stays within the hook's timeout ([f3d8c45](https://github.com/Muratovnik/assay/commit/f3d8c450e5e7d02a218d7422408a2834afb25155))

## [0.24.0](https://github.com/Muratovnik/assay/compare/v0.23.1...v0.24.0) (2026-10-12)

### Features

* **hooks:** subagents get the Assay skill check at their start in Claude Code and Codex, since they never receive the per-request check; it says the skills their packet names apply and where to read each SKILL.md without the skill tool. In Claude Code the skill gate also holds a subagent's report to the skills that subagent loaded. route-subagents packets now name the Assay skills their work needs ([ec035d3](https://github.com/Muratovnik/assay/commit/ec035d39e254b9ef1bb4831b2b200e1a9510e05a))
* **retrospective:** add a tool-neutral retrospective skill that reviews a period of agent work for recurring friction, reconciles it with the rules already in force and proposes evidence-backed, owner-routed changes for the user to decide ([b59b7a1](https://github.com/Muratovnik/assay/commit/b59b7a1a90dbf2f3781bf7eafb9056a57309f276))

## [0.23.1](https://github.com/Muratovnik/assay/compare/v0.23.0...v0.23.1) (2026-10-12)

### Bug Fixes

* **route-subagents:** the refusal of an agent launch made inside a Claude subagent no longer starts with a doubled `Assay:` prefix ([603f28e](https://github.com/Muratovnik/assay/commit/603f28e7f2eff653921720dd14fdc7be007eba6c))

## [0.23.0](https://github.com/Muratovnik/assay/compare/v0.22.0...v0.23.0) (2026-10-12)

### Features

* **route-subagents:** with an evidence-only Claude configuration the hook refuses an agent launch made inside a subagent, since Claude Code lets subagents nest by default and such a child skips the primary's route choice; the refusal names the one-level rule and tells the worker to do the step itself or name it in its report. Codex hook input does not name the calling agent, so the references point to `agents.max_depth` there and say why the rule exists ([6cde3c5](https://github.com/Muratovnik/assay/commit/6cde3c559b0bccfe344a2fad02f5dbc7e9c8cbf3))

## [0.22.0](https://github.com/Muratovnik/assay/compare/v0.21.0...v0.22.0) (2026-10-12)

### Features

* **route-subagents:** with a route table configured, a spawn the table does not check (a continuation, an owner-exempt agent type or a switched-off check) gets a short pointer to the table and the rule for choosing a class instead of the advisor-era launch reminder; without a table the reminder is unchanged ([6aa22d6](https://github.com/Muratovnik/assay/commit/6aa22d6fcdafd640eccb5102edd1de1fa755ba45))

## [0.21.0](https://github.com/Muratovnik/assay/compare/v0.20.0...v0.21.0) (2026-10-12)

### Features

* **route-subagents:** a route-table refusal now also says how to choose a class: by the work, not by a pair chosen beforehand, and the less demanding class when two fit; an admitted launch gets a note naming its class and asking for a one-line reason, which nothing enforces. A session still holding an older skill learns the rule from the hook reply alone ([9e04d7d](https://github.com/Muratovnik/assay/commit/9e04d7ddf5ba1b14603ee9c4b245505539ebcca0))

### Bug Fixes

* **route-subagents:** show a Codex task-name example the client accepts (`gather_...`) in a class refusal ([7489836](https://github.com/Muratovnik/assay/commit/748983659575c6f448e7d21670241cc64f5d8cd7))

### Documentation

* **hooks:** say that a Claude launch without a route table must name both model and effort ([a142ee4](https://github.com/Muratovnik/assay/commit/a142ee4e329db9e7fb27690d9562e6af9484c2bb))

## [0.20.0](https://github.com/Muratovnik/assay/compare/v0.19.0...v0.20.0) (2026-10-12)

### Features

* **route-subagents:** enforce an owner route table of task classes, each with one model and effort, on Claude `Agent`/`Task` and Codex `spawn_agent` launches in evidence-only mode: a launch declares its class at the start of the Claude `description` or the Codex `task_name` and must carry that class's pair; a missing or unknown class, another pair, a Codex `fork_turns` that inherits the parent's settings, a Codex custom agent file that pins other settings and a `CLAUDE_CODE_EFFORT_LEVEL` that overrides the call are refused with the class list; `routing_status` returns the table, and `route-candidates` proposes the cheapest cached pair within a score band of the best ([fd1835c](https://github.com/Muratovnik/assay/commit/fd1835cb0728dc3ebb6c50d6f51b359f170fc4c0))

### Documentation

* **route-subagents:** make the route table the default routing path and mark the routing advisor, local task evidence and required routing as frozen; state that Claude Code 2.1.292 and later takes effort in the spawn call, that the Codex hook checks `spawn_agent` launches when a table is configured, and that `PreToolUse` runs for every tool ([e4a81ea](https://github.com/Muratovnik/assay/commit/e4a81ea19afac312bb8471d5a88bab94a51dbc47))

Without a route table, launches are checked as in 0.19.0. The table check was
exercised with synthetic hook events; a live Codex launch through it has not
yet been observed.

## [0.19.0](https://github.com/Muratovnik/assay/compare/v0.18.0...v0.19.0) (2026-10-12)

### Features

* **route-subagents:** refuse an evidence-only Claude subagent launch that names no model or no effort, so a routed child never silently inherits the session's settings, and record which model and effort each launch actually ran with as `host_observations`; `pipeline.explicit_routes: "off"` turns the check off ([9addee6](https://github.com/Muratovnik/assay/commit/9addee6a0d5b74f51a5f126db1ae44ce01f3be94))
* **route-subagents:** bind benchmark labels to the available models by the host provider's brand instead of a stored table of names, so a new model binds as soon as it is in the inventory; ambiguous or duplicate labels are excluded rather than guessed ([249998e](https://github.com/Muratovnik/assay/commit/249998e817e8509e4eeca34cbbc7f46c210e842b))
* **route-subagents:** take Claude's effort levels from the client, so an inventory entry may omit them, and reject placeholders such as `default` or `inherit` as levels ([46809a4](https://github.com/Muratovnik/assay/commit/46809a42b8764769f06bf912635a500255d5a3ed))
* **route-subagents:** keep a route whose published score interval lies wholly below an adequate alternative's out of price selection, and choose between unpriced routes by effort and measured quality instead of candidate ID ([5967587](https://github.com/Muratovnik/assay/commit/59675873bfc3d8d7618e1f466c84e20939c53544))

## [0.18.0](https://github.com/Muratovnik/assay/compare/v0.17.7...v0.18.0) (2026-10-11)

### Features

* **hooks:** replace the English/Russian phrase hints with a short per-request skill check: the agent states which Assay skills apply and loads them, whatever the language of the request; explicit skill choices still work ([20282e0](https://github.com/Muratovnik/assay/commit/20282e01ba73a069a39d9d7df7dca2474e8d5e98))
* **hooks:** in Claude Code, continue a turn whose reply names Assay skills the session has not loaded, so they are loaded and the work is checked against them; the skill check now asks for the loads before any other tool call and judges skills by the task rather than by the tools at hand ([39ade63](https://github.com/Muratovnik/assay/commit/39ade63482bd52345958df8f9b1242a7bb1ce5f9))

### Bug Fixes

* **evidence-research:** treat how a current product or tool behaves, and whether a ready-made solution exists, as research rather than a lookup from memory ([fa90c2e](https://github.com/Muratovnik/assay/commit/fa90c2e246c1a5a4e8a47caa21185e2e2af2ab62))
* **hooks:** let the read-only reviewer and documentation researcher return their reports in Claude Code, and let the researcher use the web tools its profile grants ([cbc52d2](https://github.com/Muratovnik/assay/commit/cbc52d2654633f21adeaaa7cd807970a39a9b3e5))
* **profiles:** launch the read-only reviewer and documentation researcher only when delegation has been authorized ([87d06f3](https://github.com/Muratovnik/assay/commit/87d06f35cab65b047e3cacd7e8326f24fd4728ff))
* **routing:** keep rejected or unavailable routing from launching subagents with inherited maximum settings, and check fallback launch arguments locally ([3ca06ba](https://github.com/Muratovnik/assay/commit/3ca06ba79e3493c6871a3ec2edc9d7f627a12751))

## [0.17.7](https://github.com/Muratovnik/assay/compare/v0.17.6...v0.17.7) (2026-10-11)

### Bug Fixes

* **tests:** create scratch parents for routing telemetry and hook identity fixtures in fresh checkouts ([c311020](https://github.com/Muratovnik/assay/commit/c31102066d5a15ed07c9754b74cc17665ab56c9b))

## [0.17.6](https://github.com/Muratovnik/assay/compare/v0.17.5...v0.17.6) (2026-10-11)

### Features

* **routing:** retain task and execution evidence for retrospectives with explicit privacy controls ([a47eedb](https://github.com/Muratovnik/assay/commit/a47eedb7df6184ae56739564dbd309e8f3cdbaea))

### Bug Fixes

* **routing:** preserve boundaries and distinguish requested launch settings from observed native execution in telemetry ([996ed8d](https://github.com/Muratovnik/assay/commit/996ed8d1e58a0290f4071b1283713aeb7c2ceb40))
* **routing:** reject invalid advisor exchanges before execution and preserve their diagnostic evidence ([42891c0](https://github.com/Muratovnik/assay/commit/42891c0985a20d1b31cb76cc1c035729aea24d6b))
* **routing:** provide bounded reviewer handoffs, correct Codex and Claude usage identity, and restrict reading profiles to the capabilities their clients can enforce ([9025bf4](https://github.com/Muratovnik/assay/commit/9025bf44bd31bbe828f1dc2ef9db0f64d8fb31bf))

Reviewer launches now require the objective, review mode, frozen contracts,
snapshot, owned scope and oracle status. Codex reading profiles disable shell,
apps, goals and further delegation; Claude profiles use a reading-tool allowlist.
Hook enforcement still depends on native hook trust and available worker identity.
These changes do not establish general task-adequacy accuracy or subscription
quota savings.

## [0.17.5](https://github.com/Muratovnik/assay/compare/v0.17.4...v0.17.5) (2026-10-10)

### Bug Fixes

* **technical-writing:** trace acquisition, prerequisites and first use through the reader's own task and actual artifact handoffs; clarify delegated checks and validate evidence reconstruction metadata before writing files ([e8a7732](https://github.com/Muratovnik/assay/commit/e8a7732aeb7b228d971ad168c42c696913f779f4))

The retained study distinguishes failed original workflows from a separately
corrected derivative. Its reserved comparison is a tie; it does not establish a
general improvement in effectiveness or autonomous reliability.

## [0.17.4](https://github.com/Muratovnik/assay/compare/v0.17.3...v0.17.4) (2026-10-09)

### Bug Fixes

* **routing:** preserve adequate selection, dispatch identity and complete cost evidence ([bd39402](https://github.com/Muratovnik/assay/commit/bd39402379bc54e6d4d6fae8039010a79b518ea3))

## [0.17.3](https://github.com/Muratovnik/assay/compare/v0.17.2...v0.17.3) (2026-10-09)

### Bug Fixes

* **evals:** validate UI case/rubric pairs and labelled trigger formats, and preserve complete runtime resources in frozen skill packets while excluding evaluator data ([dd57baf](https://github.com/Muratovnik/assay/commit/dd57baf243b2c4f5a9fec5694efeab26a7c64afd))
* **writing:** match content and detail to the document's purpose, distinguish durable records from transient prose, and keep examples and review reports within the reader's needs ([a9a7b74](https://github.com/Muratovnik/assay/commit/a9a7b746c382be1f57cd960be1635ec6b005fc85))

## [0.17.2](https://github.com/Muratovnik/assay/compare/v0.17.1...v0.17.2) (2026-10-08)

### Bug Fixes

* **writing:** select claims and detail for the document's purpose, check delivered review reports for unnecessary repetition, and preserve the narrower scope of copyedits and preserve-all requests ([4812353](https://github.com/Muratovnik/assay/commit/4812353dda751a4818eebff2b50a154262961b83))

## [0.17.1](https://github.com/Muratovnik/assay/compare/v0.17.0...v0.17.1) (2026-10-07)

Delegation uses task-specific recommendations by default. A binding caller
choice now requires a declared justification or an actual user-confirmation
reference, including partial choices and choices with an omitted origin.

### Bug Fixes

* **routing:** reject unexplained caller overrides before retrieval, preserve justified exceptions and their provenance, retain history privacy and diagnostic replay, and keep user choices and dispatch constraints binding ([6e676b1](https://github.com/Muratovnik/assay/commit/6e676b14bb67c5114f933fb23c1e8115f6eb39bf))

## [0.17.0](https://github.com/Muratovnik/assay/compare/v0.16.1...v0.17.0) (2026-10-07)

Native routing now asks whether each model and effort pair can meet the concrete
assignment, then compares measured costs among adequate candidates. New configs
use this policy; existing configs retain their declared policy until explicitly
migrated with `migrate-config --native-decisions`.

### Features

* **routing:** use named task-adequacy questions and packet-local evidence, select adequate routes by comparable benchmark or supported paired task costs, separate unknown adequacy and cost from fallback, and include task criteria and privacy scope in cache identity ([2da38a0](https://github.com/Muratovnik/assay/commit/2da38a0cc22d0f12743729f6a63838ed45a4e4fb))

### Bug Fixes

* **routing:** remove the shared 24 KiB native input ceiling while keeping a separate result limit and complete candidate inventory ([14c656e](https://github.com/Muratovnik/assay/commit/14c656e19140758572a97bc895a2993177ef743d))
* **routing:** preserve explicit-choice provenance and distinguish selected routes from recorded fallback ([0a481a9](https://github.com/Muratovnik/assay/commit/0a481a97ea4b07278346631fde241310451f1acf))
* **routing:** compare benchmark quality and expense without anchoring the recommendation to the caller baseline ([671c860](https://github.com/Muratovnik/assay/commit/671c8607526cda2dc461d31d54cd0e45434cf441))
* **routing:** preserve packet assessment bindings when cached advice is reused ([a8f2542](https://github.com/Muratovnik/assay/commit/a8f2542e5b33c20dd3461d0faf8fda11e55edf39))
* **routing:** put readable quality and expense evidence alongside the complete native snapshot ([a1e4d2d](https://github.com/Muratovnik/assay/commit/a1e4d2d3ba6470fd30e4408533b9b7eb092b3117))
* **routing:** deliver large private Claude inputs through native tools and validate foreground replies ([c795675](https://github.com/Muratovnik/assay/commit/c79567504ff2f482d64fc89ac2c889131796aca6))
* **routing:** accept an omitted empty uncertainty list for known assessments while requiring grounds for unknown judgments ([6a6eafe](https://github.com/Muratovnik/assay/commit/6a6eafe2d9fc30e113fd665909cae4fa058cc680))

Cost comparisons stay within matching cohorts and cost units. Task inference,
unmeasured alternatives and conflicting evidence remain explicit uncertainties;
benchmark USD does not establish subscription quota savings or the cost of a new
assignment. Structural checks do not establish the accuracy of every adequacy
judgment.

## [0.16.1](https://github.com/Muratovnik/assay/compare/v0.16.0...v0.16.1) (2026-10-06)

Technical documentation now selects material for its reader and publication
surface before arranging it, and the finished draft is reviewed for passages
that add nothing this reader needs. Three foundational research studies are
published in English and Russian.

### Bug Fixes

* **technical-writing:** select, condense, move or remove material for the reader, task, publication surface and authorized scope before choosing headings; make README demonstration, installation and first-use blocks conditional, so a catalog-managed install or automatic operation gets no ritual section; review the finished draft for re-explained familiar terms, claims repeated across prose, headings and table cells, process provenance and purposeless modifiers, while keeping necessary conditions, newcomer explanations, acceptance evidence and required notices; reconcile related current claims after a behavior change; keep the preservation checker's strict exit codes and report an authorized deletion instead of hiding it; add 13 public regression cases and two discovery inputs ([d5766ab](https://github.com/Muratovnik/assay/commit/d5766ab2670dc1fd98127cab8bd2764d6196be0f))

### Documentation

* **research:** publish the research-quality, software-engineering and LLM reasoning and behavior control studies in English and Russian, with paired indexes ([46740f2](https://github.com/Muratovnik/assay/commit/46740f2eb8d0db046eec2842f8b20a0354837ee6))

The technical-writing change was exercised on a small set of synthetic tasks
with one model configuration, and those tasks are now public. Automatic
discovery, other models and broader prose quality have not been established.

## [0.16.0](https://github.com/Muratovnik/assay/compare/v0.15.0...v0.16.0) (2026-10-06)

Code changes now establish the capability a guarantee needs and consider
existing implementations before writing their own, entered by concrete kinds of
behavior rather than a judgment of materiality. Corrections and acceptable
examples can be kept as explicit local records for later review, and the Claude
evidence reviewer promises only the boundary the client keeps.

### ⚠ BREAKING CHANGES

* **profiles:** the Claude `evidence-reviewer` is a bounded reader with `Read`, `Grep` and `Glob`; it no longer reruns the oracle or loads skills, so callers include snapshot-bound receipts for the named oracle and pass audit criteria by path, and a packet without receipts is refused; the Codex projection keeps the oracle ([18fd6c6](https://github.com/Muratovnik/assay/commit/18fd6c6b023a0c53656bb96cffbdc83db2442b3b))

### Features

* **code-change:** establish which capability provides an unchecked guarantee before choosing the implementation; enter the reuse reference before writing or keeping own code for behavior that commonly has an existing implementation, such as parsing, validation, retries, caching, dates, hashing, CLI arguments, HTTP clients, pathfinding or asset loading; name a semantic mismatch as the gap instead of skipping the check; report the decision in a `Reuse:` line and an unrequested missing capability in an optional proposal line ([18fd6c6](https://github.com/Muratovnik/assay/commit/18fd6c6b023a0c53656bb96cffbdc83db2442b3b))
* **implementation-planning:** list the conditions a project should supply, separating observable facts from owner decisions, and the costly decision categories that need the contract check, each with a nearby control ([18fd6c6](https://github.com/Muratovnik/assay/commit/18fd6c6b023a0c53656bb96cffbdc83db2442b3b))
* **evidence-research:** borrow code, behavior or assets from another project through one procedure for provenance, terms, compatibility and the permitted operation; mark sources recalled from memory as not opened, name independence axes, compare on a discriminating basis without a query quota and stop in four stated situations ([18fd6c6](https://github.com/Muratovnik/assay/commit/18fd6c6b023a0c53656bb96cffbdc83db2442b3b))
* **hooks:** record corrections and allowed examples with an explicit command, keep the storage mode separate from the optional correction-grammar trigger, review metadata records with codes and a basis reference instead of text, and print the record command in `doctor`; recognize Russian lookups for an existing implementation ([18fd6c6](https://github.com/Muratovnik/assay/commit/18fd6c6b023a0c53656bb96cffbdc83db2442b3b))

### Bug Fixes

* **route-subagents:** keep the session reminder to three sentences while preserving the subagent planning step for any wording of the request; add the routing checklist at session start only when routing is configured, and tell packet builders what a reviewer without the oracle needs ([18fd6c6](https://github.com/Muratovnik/assay/commit/18fd6c6b023a0c53656bb96cffbdc83db2442b3b))
* **tools:** check heading anchors in links between skill files ([18fd6c6](https://github.com/Muratovnik/assay/commit/18fd6c6b023a0c53656bb96cffbdc83db2442b3b))

### Documentation

* **how-to:** describe project conditions for agents, client settings that guard tests and check configuration, feedback records with their privacy limits, and what each install route lacks ([18fd6c6](https://github.com/Muratovnik/assay/commit/18fd6c6b023a0c53656bb96cffbdc83db2442b3b))

The added evaluation cases are public synthetic examples, and no model run was
performed for this release. Better decisions, task outcomes or lower cost have
not been established.

## [0.15.0](https://github.com/Muratovnik/assay/compare/v0.14.0...v0.15.0) (2026-10-04)

Task continuation now recovers the selected work, current constraints and
applicable verification. Repairs trace connected preparation stages to the
consumer outcome, and command receipts can compare named inputs with a retained
successful run.

### Features

* **workflow:** load relevant methods before decisions, preserve live hints for plain continuation requests, carry unresolved outcomes and applicable evidence between stages, compare exact command receipts with explicit acceptance limits, and evaluate delivered artifacts with five executable scenarios and valid controls ([26f00fd](https://github.com/Muratovnik/assay/commit/26f00fd414c9a16194cc8b554bb05f474c277b11))

### Bug Fixes

* **tests:** publish complete readiness markers separately for each acquisition worker and verify that cancellation stops every detected process, releases the source lock and preserves cache failure semantics ([26f00fd](https://github.com/Muratovnik/assay/commit/26f00fd414c9a16194cc8b554bb05f474c277b11))

Both collections delivered all five public synthetic exercises in a bounded
comparison. General improvements in task success and execution cost remain
unestablished.

## [0.14.0](https://github.com/Muratovnik/assay/compare/v0.13.0...v0.14.0) (2026-10-04)

Code changes now choose evidence of correctness before deciding to add tests.
Existing coverage can be reused when sufficient, while explicit testing requests,
required project checks and real consumer boundaries retain their protection.

### Features

* **code-change:** choose verification before adding tests, distinguish diagnostic checks from regression protection, refresh results when relevant inputs change, and reconcile completion with the original consumer outcome; planning links to this decision and test-writing retains independent expectations ([8531707](https://github.com/Muratovnik/assay/commit/853170764f9515aaa288679290a7fbc183de8e0d))

The additional evaluation cases are public synthetic examples. Improved task
outcomes and lower execution cost have not been established by a paired comparison.

## [0.13.0](https://github.com/Muratovnik/assay/compare/v0.12.1...v0.13.0) (2026-10-04)

UI delivery now researches suitable references before custom implementation,
starting with the existing design system and the concrete gap. Runtime changes
connect generated-code compilation, actual build inputs and identity lifetime to
evidence from the reached execution stage. Codex SessionEnd hooks use the client's
three-second timeout limit.

### Features

* **ui:** research visual direction, component patterns or product behavior before a material custom implementation; use Refero Styles and The Component Gallery as optional reference catalogs, record the mechanism, fit, limits and adoption decision, and reuse sufficient existing evidence for local repairs ([795482b](https://github.com/Muratovnik/assay/commit/795482b9fd0698f04e41d2a40afe03c5ca829d6a))

### Bug Fixes

* **skills:** validate final generated code with the operation's compiler and references, account for actual runtime inputs and scoped drift, test identity guarantees over the consumer's required lifetime, and distinguish enabled functions, reached stages and helper success from completed operations; add 12 decision scenarios without claiming measured task effectiveness ([8200322](https://github.com/Muratovnik/assay/commit/820032212f18e86d8cbcba1c508b100611c6cfcd))
* **hooks:** set Codex SessionEnd to three seconds so loading the plugin no longer requires the client to clamp its timeout; preserve other hook limits ([cfdccc1](https://github.com/Muratovnik/assay/commit/cfdccc1541b967c52b02bb324599961c7f548732))

### Documentation

* **ui-delivery:** refresh Figwright 0.6.0 guidance for end-to-end connection checks, process-scoped file claims, actual resize results and variant property ownership; pin source references and retain older-adapter recovery paths conditionally ([427e345](https://github.com/Muratovnik/assay/commit/427e345a5c9a0d1cec6290e70be20884f5eff2c5))

## [0.12.1](https://github.com/Muratovnik/assay/compare/v0.12.0...v0.12.1) (2026-10-02)

Planning and delegation now connect risky dependencies to evidence from their
real consumers. Resource recovery distinguishes partial acquisition, cancellation
and an uncertain result after a lost reply. Routing receipts report invalid input
instead of silently dropping it.

### Bug Fixes

* **workflows:** verify material prerequisites before dependent work, test real producer output at its consumer and check the supported delivery path; preserve resource ownership through failures, distinguish a product defect from a wrong oracle or broken fixture, and retain current evidence in handoffs; add 13 public regression and control scenarios for evaluating these decisions ([f39fc01](https://github.com/Muratovnik/assay/commit/f39fc0170a4a34b0e90151c66a0bc876b4fe2bed))
* **hooks:** honour an explicit English or Russian plan-only modifier in the first request paragraph, including restored session hints, while preserving explicit skill choices and ignoring quoted examples ([f39fc01](https://github.com/Muratovnik/assay/commit/f39fc0170a4a34b0e90151c66a0bc876b4fe2bed))
* **route-subagents:** expose typed receipt input and output schemas, reject unknown fields and malformed or excessive evidence references with actionable errors, preserve supported legacy aliases and nullable observations, and keep CLI help usable without the optional MCP SDK ([f39fc01](https://github.com/Muratovnik/assay/commit/f39fc0170a4a34b0e90151c66a0bc876b4fe2bed))

## [0.12.0](https://github.com/Muratovnik/assay/compare/v0.11.0...v0.12.0) (2026-10-01)

Subagent routing now starts by identifying useful, bounded work before substantial
solo work begins. Delegation hints preserve the requested primary workflow when
the optional routing skill is unavailable or disabled.

### Features

* **route-subagents:** plan useful delegation around a concrete outcome, its consumer, launch timing and full cost; defer a packet only with a specific trigger, and check and use its return before integrating it; session reminders introduce this planning step early, with bounded English and Russian hints for direct delegation requests ([96096c1](https://github.com/Muratovnik/assay/commit/96096c16e35d93788352e9f6db869058c0b47d89))

### Bug Fixes

* **hooks:** preserve implementation, review or research as the primary workflow when the delegation hint is disabled, missing or explicitly negated; recognise file paths, dotted identifiers and URLs inside delegation arguments without crossing sentence boundaries, and invalidate saved intent when the delegation grammar changes ([96096c1](https://github.com/Muratovnik/assay/commit/96096c16e35d93788352e9f6db869058c0b47d89))

## [0.11.0](https://github.com/Muratovnik/assay/compare/v0.10.0...v0.11.0) (2026-09-30)

Assay now gives bounded skill hints for the current prompt and client, and
preserves required routing decisions when optional hints are unavailable.
UI delivery and comment cleanup retain the evidence needed to verify a change.
Existing evidence-only routing configurations keep their behavior.

### ⚠ BREAKING CHANGES

* **route-subagents:** private advisor launches in Claude required mode now need `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` in the environment that starts Claude; without it the guard refuses the launch, because background completion notifications can expose the private advisor result; this native switch disables all background tasks for that Claude session, including worker and Bash tasks; Assay does not change client settings automatically ([9ef9a84](https://github.com/Muratovnik/assay/commit/9ef9a84f0036b571724cb7560dcaf8e683c64c15))

### Features

* **hooks:** add client-specific manifests, prompt hints, bounded optional session state, diagnostics and read-only routing preflight; reintroduce skill reminders after resume and compaction, omit quoted examples and code from prompt matching, and keep basic reminders and required routing guards available without the optional parser ([9ef9a84](https://github.com/Muratovnik/assay/commit/9ef9a84f0036b571724cb7560dcaf8e683c64c15))
* **skills:** preserve UI evidence through implementation and handoff, and keep unresolved feedback and essential evidence when cleaning up comments ([2394b5a](https://github.com/Muratovnik/assay/commit/2394b5a05afaf33f07920929a374d2dd29faa237))

### Bug Fixes

* **route-subagents:** replace private Claude advisor returns with schema-valid neutral results, preflight every selectable advisor route against its generated definition, and refuse protected launches on unsupported required-mode adapters ([9ef9a84](https://github.com/Muratovnik/assay/commit/9ef9a84f0036b571724cb7560dcaf8e683c64c15))

## [0.10.0](https://github.com/Muratovnik/assay/compare/v0.9.0...v0.10.0) (2026-09-29)

Required routing now passes the routed model in the Agent call and generates
definitions only for effort, which the call cannot carry. A rolling alias is
resolved by the host rather than guessed, a configured baseline answers when the
advisor cannot, and every route is checked before the first launch.
Evidence-only configurations keep their behavior.

### ⚠ BREAKING CHANGES

* **route-subagents:** required mode needs a `baseline`, and without one launches outside `unrouted_agents` are refused; agent types in `unrouted_agents` no longer inherit the parent's model but launch with the baseline model unless the configuration gives them a model or `"inherit"`, and a different model from the caller must be routed; generated definitions no longer stop a worker whose observed effort differs from its route, the mismatch blocks continuation once it stops; run `tools/assay.py claude-routes` again after upgrading, then `claude-routes --prune` to remove the definitions of 0.9.0 ([e4521bb](https://github.com/Muratovnik/assay/commit/e4521bb985eb615c4308d8f3ec247b5c4a21204b))

### Features

* **route-subagents:** route a profile listed in `pipeline.profiles` with the model alias in the Agent call and one generated definition per profile and effort, keeping model-pinned variants for full model IDs, which the call does not accept; record what the host resolves each alias to, so a changed resolution becomes an inventory event that suspends the alias's confirmed evidence names until `inventory-confirm` runs again; select the baseline as a fallback when the advisor abstains, gives invalid advice, ends without a result or is disabled; report which cached benchmark sources name each inventory model with up to five candidate spellings, and confirm one with `inventory-confirm --evidence-name`; check every selectable route, the baseline per profile and the model of each exempt type in `doctor` and `routing_status`; keep the launch reminder silent on Claude launches in required mode, and delete the generation lock with `claude-routes --remove` ([e4521bb](https://github.com/Muratovnik/assay/commit/e4521bb985eb615c4308d8f3ec247b5c4a21204b))

## [0.9.0](https://github.com/Muratovnik/assay/compare/v0.8.0...v0.9.0) (2026-09-29)

Skill evaluation adds evaluation design and bounded iterative improvement, and
route-subagents adds an opt-in required routing mode for Claude Code. Every
existing routing configuration keeps its behavior unless it selects that mode.

### Features

* **route-subagents:** add an opt-in required routing mode for Claude Code in which a separately launched advisor fetches its private input and submits its own answer, workers run through immutable model/effort definitions generated by `tools/assay.py claude-routes`, and the plugin hook admits only registered launches; user choices, owner-listed native agents and existing agent definitions stay usable, the inventory is renewed without a reconnect, and `claude-routes --remove` uninstalls the definitions; without `pipeline.mode: "required"` the hooks return no decision and the evidence-only workflow is unchanged ([54edf80](https://github.com/Muratovnik/assay/commit/54edf80f13a7bd5bfdd76aeae43c05a344cec079))
* **skill-evaluation:** design an evaluation with a covered task population, calibrated evaluators, blinded and order-varied comparisons and separate working, selection and final evidence, and improve a skill in bounded steps against a fixed baseline, objective, budget and stopping rule; optional case metadata is validated and the repository accepts only public metadata ([f00e1e9](https://github.com/Muratovnik/assay/commit/f00e1e93fc8f7a23f89c6d7b9d99e569ec44fb2d))

## [0.8.0](https://github.com/Muratovnik/assay/compare/v0.7.0...v0.8.0) (2026-09-26)

Two new methods: product flow mapping, which reconstructs an existing product's
journeys from evidence for a redesign or test handoff, and research-driven change,
which carries an evidence-backed change through planning, implementation, review
and delivery. Three skills are renamed to match their scope, and the source checks
now parse metadata and links with maintained parsers and check every skill as a
standalone copy.

### ⚠ BREAKING CHANGES

* `code-maintenance` is now `code-change`, `operations-ui-delivery` is now `ui-delivery` and `skill-design` is now `skill-evaluation`, together with their catalog IDs, native link targets and adapters; no old-name aliases are shipped, so remove existing links with the previous revision before installing this one ([7716739](https://github.com/Muratovnik/assay/commit/7716739440ffa2eed65012a2ceb5069a7467a034))

### Features

* **product-flow-mapping:** reconstruct an existing product's journeys and trace its screens, states and controls to evidence, keeping observed, adopted and proposed behavior apart, with a bidirectional inventory and paired description and screenshot frames for a designer; UI acceptance and design transfer route journey reconstruction to it, and test writing consumes the same scenarios ([630e59c](https://github.com/Muratovnik/assay/commit/630e59ca2164a468df851a52318150d33827a947))
* **research-driven-change:** carry a change from need through evidence, decision, plan unit, implementation, verification and the requested delivery, entering at existing research, a plan, a changed artifact or review feedback without restarting sufficient prior work; research, planning, code change, skill evaluation and audit link back to it and keep their own authority ([5b76f5c](https://github.com/Muratovnik/assay/commit/5b76f5c5f12f5ad0116af940308fb83a5862e87b))

### Bug Fixes

* parse skill frontmatter and adapter YAML with one local safe loader and check name, description, compatibility, allowed-tools and metadata against the Agent Skills specification; parse links with markdown-it-py, including reference links and HTML resources, and check the full collection and every single skill in copied layouts with declared optional peers; `uninstall-links` no longer depends on unrelated publication checks but still refuses linked sources, foreign targets and modified adapters ([7716739](https://github.com/Muratovnik/assay/commit/7716739440ffa2eed65012a2ceb5069a7467a034))

## [0.7.0](https://github.com/Muratovnik/assay/compare/v0.6.0...v0.7.0) (2026-09-26)

Two new methods: implementation planning for a bounded change or a staged
roadmap, and software architecture for boundaries, contracts and code placement.
Skills now link to the method that owns a rule instead of restating it, so each
criterion has one owner.

### Features

* **implementation-planning:** plan a bounded change or a staged roadmap from the actual project, with outcome-sized units, real dependencies, observable acceptance and the readiness of the next stage, then replan affected work and continue safely after an interruption; code maintenance, UI delivery and independent audit link to it, and independent audit also reviews plans ([74a203c](https://github.com/Muratovnik/assay/commit/74a203c6f33f29c48fd5b58b1fe022ffed0a5dd5))
* **software-architecture:** reconstruct a system's current architecture, design boundaries, place and share code, assess a proposal or an implementation and apply an adopted FSD profile; code maintenance, implementation planning and independent audit link to it for boundary, contract and placement decisions ([07eecca](https://github.com/Muratovnik/assay/commit/07eecca30e936e3540aa34c0057ddc6b917418b4))

### Bug Fixes

* **skills:** give each contract and reuse criterion one owner: planning keeps contract-change authority and recovery from recurring complaints, effective quality checks keep exception and end-state probes, reuse and migration keep delegation, exception approval and the terminal-state policy; a facade now expresses visual tokens through the library's theme where one exists ([06d9236](https://github.com/Muratovnik/assay/commit/06d92362e771277b62f1e0a9f03979ec0babd06a))

## [0.6.0](https://github.com/Muratovnik/assay/compare/v0.5.0...v0.6.0) (2026-09-23)

Subagent routing now scopes vendor guidance to the exact models a host has and
brings benchmark evidence up to date when that inventory changes. The UI skill
gains a procedure for organizing a design-system library for its consumers and
a clearer account of what a complete transfer requires.

### Features

* **operations-ui-delivery:** organize a design-system library for its consumers, cover broad transfer completeness and capture readiness, add Figma library mechanics through the Figwright adapter, and resume interrupted multi-step work from the current artifact ([f005a6c](https://github.com/Muratovnik/assay/commit/f005a6cd2f036b8b5f8d0de8cdd60b9206fe10ac))
* **route-subagents:** scope GPT-6 and Opus 5.5 guidance to the models and surfaces it documents, match reviewed CursorBench model names, give a newly confirmed inventory one bounded early benchmark check with per-model matching diagnostics, and read Terminal-Bench 4.0 from the publisher's public JSON API before the opt-in browser route ([519cf94](https://github.com/Muratovnik/assay/commit/519cf94698ccc9bc6af625df8cfb18713e4f8d9f))

### Bug Fixes

* **route-subagents:** check a new inventory only against sources the host can fetch, so a browser-only source with the browser disabled keeps its fresh snapshot instead of recording a failure and backing off ([066cf4f](https://github.com/Muratovnik/assay/commit/066cf4f6a96f7802c91eb0bdd9dd5a4199391a30))
* **route-subagents:** report fresh data during a backoff as cached, and evict the oldest inventory checks first when the history is full ([f56e4a4](https://github.com/Muratovnik/assay/commit/f56e4a41ac776c8d31daf5e47f2374fa864eb290))
* **route-subagents:** let an enabled browser read Terminal-Bench when the API refuses an anonymous read; rate limits and other client errors still never substitute for it ([f5de75b](https://github.com/Muratovnik/assay/commit/f5de75b637ee05b36896c2d94125132ed94bd0bc))

Guidance scope and model-name matching are registry contracts checked against
fixtures, not live retrievals or model evaluations; confirm the Terminal-Bench
API with the online smoke in the installed environment before relying on it. The
new UI decision cases are specifications, and no behavioral run is claimed.
Reconnect the MCP server after updating its code.

## [0.5.0](https://github.com/Muratovnik/assay/compare/v0.4.0...v0.5.0) (2026-09-21)

The operational UI skill now covers the whole life of a UI artifact: designing a
new screen, implementing a reference in code, transferring an existing interface
into an editable design, editing a component library, and reviewing any of them.

### Features

* **operations-ui-delivery:** cover every layout mode from one entrypoint and add conditional procedures for the component system, design transfer and the Figwright adapter ([856bbc1](https://github.com/Muratovnik/assay/commit/856bbc1a8af3b22f5843b60575edc74c5f766ee6))

Each mode names what establishes quality and which check distinguishes it. The
new procedures own what the existing ones did not: shared bases, transitive
reuse and property effects that must be observable; the duties that only a
transfer carries, from fixing the source to migrating without breaking
relations; and the adapter rules for reading documentation before choosing a
method, checking every result and recovering from a partial write. Existing
owners gained the source of truth for each decision, theme and token resolution
through the composition, geometry depth, asset provenance and capture readiness.

These are instructions, not a runner: nothing here installs a tool or measures
behavior. The library-organization commands are named from the adapter source
at a pinned revision ([baa643f](https://github.com/Muratovnik/assay/commit/baa643f56e550788d44080035c3cd58f2e8985cf)),
so a client should still be asked which tools it exposes.

## [0.4.0](https://github.com/Muratovnik/assay/compare/v0.3.0...v0.4.0) (2026-09-20)

### Features

* **routing:** ship plugin reminders for applicable skills at session start and after context compaction, and reinforce required routing before subagent launches ([e248ab8](https://github.com/Muratovnik/assay/commit/e248ab842fa200b93107b13ec4855bd7f2f0e716))

Reminders are included in the full Codex and Claude Code plugin. They require
Python 3.11+ available as `python`; Codex also requires native hook trust.
Skills-only installations do not connect plugin hooks. These bounded reminders
make no model or network calls and do not enforce or authorize delegation.

## [0.3.0](https://github.com/Muratovnik/assay/compare/v0.2.0...v0.3.0) (2026-09-20)

Subagent routing gains optional advice, historical task evidence and estimates of
the cost of a complete work chain. Recommendations remain advisory: the caller
chooses and launches workers using its current model inventory.

### Features

* **routing:** request bounded advice through a caller-selected native economy model or the optional Jev adapter, with policy checks and local decision history; external advice requires separate consent ([b8bd160](https://github.com/Muratovnik/assay/commit/b8bd160a87480a2b452b3c66ba02948efe977cca))
* **routing:** retrieve similar measured tasks and estimate complete-chain costs, including retries, verification and coordination; API prices, tokens and subscription quota remain separate, and missing measurements stay unknown ([04e58f9](https://github.com/Muratovnik/assay/commit/04e58f9929a59ab29e7b618f2475d5fb58b29a9c))
* **routing:** automatically prepare a missing public task corpus when task evidence is enabled, or prefetch it with `task-setup`; pinned source checksums, cache reuse, offline mode and download status cover the first-use workflow ([9926ea1](https://github.com/Muratovnik/assay/commit/9926ea16bf27e0ea443748fd12a4766bd60a4d85))

### Bug Fixes

* **routing:** retain historical results and costs when the source models are absent from the current inventory, without transferring their scores to newer models or letting empty candidate estimates crowd out evidence ([54c3fba](https://github.com/Muratovnik/assay/commit/54c3fba539a3545ae1e56216ad6bc994c20f16e4))

Task evidence is opt-in through `task_evidence.enabled` in a v2 routing
configuration. The initial corpus covers 528 LiveCodeBench tasks and 13 historical
models; it is coding-task context, not measured subscription savings or coverage
of every workflow. Reconnect the MCP server after updating its code or configuration.

## [0.2.0](https://github.com/Muratovnik/assay/compare/v0.1.0...v0.2.0) (2026-09-19)

Two writing methods join the library, and the documentation set now exists in
English, Russian and Simplified Chinese: the README, the install guide, the
architecture and evaluation notes, the upgrade how-to, the discovery
explanation, the contributing guide and the security policy.

### Features

* **technical-writing:** a method for product documentation — README, how-to, tutorial, reference, explanation, runbook, ADR/RFC and release notes — written from its sources rather than from memory ([bd05e0f](https://github.com/Muratovnik/assay/commit/bd05e0fd4e5a83f50ae4f0f1c78c063d802213d7))
* **technical-writing:** a read-only preservation check that compares the protected regions of an edited document and reports what it could not classify instead of passing it ([a7cc3aa](https://github.com/Muratovnik/assay/commit/a7cc3aae6e19a1a1b34784ed4e35165081eba028))
* **technical-writing:** a README module with a selectable house style and two skeletons, public product and internal document ([95d39b6](https://github.com/Muratovnik/assay/commit/95d39b68cbfeb82b3e2b266bc8af8867850be787))
* **technical-writing:** the bundled README profile adopted as a project standard, scoped to the owner's public repositories and stated as such ([25293df](https://github.com/Muratovnik/assay/commit/25293dfbddb038c72b2f2844b8e029ea9f43cd5a))
* **text-writing:** an editorial method for ordinary prose — messages, letters, articles, portfolio and product copy — with separate profiles for Russian, English and Simplified Chinese ([f73fc02](https://github.com/Muratovnik/assay/commit/f73fc0221ac584b57e53e304b0ac4d536e4444c0))
* **text-skills:** a composition method shared by both writing skills ([59d0bbc](https://github.com/Muratovnik/assay/commit/59d0bbc46d7c4c68c08da208228ba1512166cf38))
* **text-skills:** the C1 method revision, with byte-exact fixtures admitted to the preservation suite ([e0d078e](https://github.com/Muratovnik/assay/commit/e0d078ec6042744d7a0fc4802f06ed139caa12ce))
* **tools:** the generated catalog block is now verified in every document that carries it, so a translated architecture page cannot drift from the catalog ([c101950](https://github.com/Muratovnik/assay/commit/c10195056563f806581eed611e91e3e8a72fcde2))

### Bug Fixes

* **technical-writing:** an unread link and an empty document are no longer reported as preserved ([d9430fc](https://github.com/Muratovnik/assay/commit/d9430fca5966c28899adf13fae41478ffe5f8bd6))
* **technical-writing:** the preservation check emits UTF-8, and a refuted region now outranks a merely unverified one in the exit code ([17adb58](https://github.com/Muratovnik/assay/commit/17adb5817e96bf12f4c8ac3f038a2a62ce2e61d7))
* **text-writing:** the protocol, the author profile and the Chinese control are exact ([1e6fb49](https://github.com/Muratovnik/assay/commit/1e6fb49d9ddc9e3577bbac7b93718e5c9642960f))
* **ci:** the exposure probe looks inside the ignored directories instead of naming them, which a fresh clone does not have ([15b0851](https://github.com/Muratovnik/assay/commit/15b085134caa0926dfcdbf846b7b55e9f33fe04d))
* **tests:** a reaped process entry is treated as a finished process ([8b93609](https://github.com/Muratovnik/assay/commit/8b936096c96ddda6419e6d97318f7c3a62f5d6a5))

## [0.1.0](https://github.com/Muratovnik/assay/releases/tag/v0.1.0) (2026-09-15)

First public release. The library existed privately before this, and those
revisions are not listed: their numbering and evidence belonged to a workspace
this repository no longer describes.

### Features

* eight skills with their references and evaluation data: `code-maintenance`, `test-writing`, `test-audit`, `independent-audit`, `evidence-research`, `operations-ui-delivery`, `route-subagents` and `skill-design` ([11c4c93](https://github.com/Muratovnik/assay/commit/11c4c930005b754217db9f23c0bbfe0d4f22f695))
* **profiles:** two agent profiles as capability boundaries rather than personas, `evidence-reviewer` and `official-docs-researcher`, neither pinning a model ([11c4c93](https://github.com/Muratovnik/assay/commit/11c4c930005b754217db9f23c0bbfe0d4f22f695))
* **install:** a guarded link lifecycle where `plan` reports every target and rollback target without writing, `install-links` preflights the whole vector before the first write, and `uninstall-links` removes only exact links or adapter bytes ([11c4c93](https://github.com/Muratovnik/assay/commit/11c4c930005b754217db9f23c0bbfe0d4f22f695))
* **render:** client manifests, profile adapters and the skills index generated from `catalog.toml` and `VERSION`, verified byte-for-byte by the source check ([11c4c93](https://github.com/Muratovnik/assay/commit/11c4c930005b754217db9f23c0bbfe0d4f22f695))
* **route-subagents:** optional benchmark-evidence routing for model and effort selection, as a local MCP server the user registers themselves ([11c4c93](https://github.com/Muratovnik/assay/commit/11c4c930005b754217db9f23c0bbfe0d4f22f695))
* **tools:** evidence utilities for repeatable checks: frozen input-only evaluation packets, command receipts, native loader inspection and scoped quality-tool probes, each executing only after an explicit `--execute` ([11c4c93](https://github.com/Muratovnik/assay/commit/11c4c930005b754217db9f23c0bbfe0d4f22f695))
* **ci:** seven source gates on Linux and Windows, a publication audit and an owner-side pre-push guard ([11c4c93](https://github.com/Muratovnik/assay/commit/11c4c930005b754217db9f23c0bbfe0d4f22f695))
