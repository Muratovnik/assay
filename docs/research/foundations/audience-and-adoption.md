# What readers value, share and use

**English** · [Русский](../../ru/research/foundations/audience-and-adoption.md)

> Research synthesis, December 28, 2026. You can read it independently of Assay. [About the studies and translations](../README.md) · [Short guide](../reader-outcomes.md)

Imagine an article on importing spreadsheets gets a single reply. A reader praises the explanation, reports that importing the file again created duplicates and supplies an example. At least one person liked the explanation. The claim that the import prevents duplicates needs revisiting. The example makes the failure reproducible. The author has good reason both to keep the explanation and to issue a correction.

This example is fictional. In a sample of technical project discussions we found 106 first replies that paired praise with a reasoned objection or a report of failure. It took reading the replies to see both sides. A comment count cannot make that distinction.

**Which question are you trying to answer?**

| Question | Where to start |
| --- | --- |
| Who needs this and what are they trying to do? | [1. The reader's task](#1-the-readers-task) |
| What belongs in the headline and what needs editing? | [2. The promise of an article](#2-the-promise-of-an-article) |
| Which articles will different counters select? | [3. How the top hundred changes](#3-how-the-top-hundred-changes) |
| Is it worth adding a number, a picture or a request? | [4. Comparing editorial choices](#4-comparing-editorial-choices) |
| What did readers approve of and what did they understand? | [5. Judgments after reading](#5-judgments-after-reading) |
| What can we publish and what survives a retelling? | [6. Venues and retellings](#6-venues-and-retellings) |
| Who replied, tried the product or helped? | [7. Reading the discussion](#7-reading-the-discussion) |
| Are more people involved and what does a second channel add? | [8. Participation and timing](#8-participation-and-timing) |
| Can people repeat the result without help? | [9. First use and independent use](#9-first-use-and-independent-use) |
| Was it worth reaching out? | [10. Incremental results and costs](#10-incremental-results-and-costs) |
| Which calculations can I repeat and what remains open? | [11. Checking the conclusions](#11-checking-the-conclusions) |

This review brings together observations of technical publications, reanalyses of public data and experiments by other researchers. We chose studies for their ability to distinguish plausible explanations for the same result. For example, more replies could reflect new participants or an increase in the number of threads. This targeted selection cannot tell us what fraction of the literature supports a particular technique.

Each section specifies what was counted and where the interpretation changes. The import examples illustrate decisions. The proposed editorial choices remain hypotheses for a particular reader. This work does not measure the effect of Assay skills.

## 1. The reader's task

In the first survey in [Voice of the users, sections 3.4 and 4.1](https://kblincoe.github.io/publications/2021_REJ_Demographics.pdf), 30.96% of 1,040 software users reported giving written feedback through at least one of the three channels studied. Of those who wrote, 77.64% used just one channel. Participants volunteered. These percentages cannot predict feedback for another product. Even a complete record of one forum can miss people with relevant experience.

Return to the import. Two very different events can prompt the question “How do I remove duplicates?” An employee may have submitted a file twice after a timeout. Another team may have combined orders with identical numbers from two shops. The first reader needs to find out what happened to the first submission. The second needs to know that order numbers are unique only within a shop. Removing rows on the strength of the number alone could erase real orders.

Reconstruct the last attempt from the input file to the person's decision. What did they see before retrying? How did they check the order count? When did the old approach work? If the import log already answers the question, show the reader where to find it. Recommending another purchase calls for evidence that the available answer falls short.

The same incident can support several publications.

| Reader's goal | A suitable piece | How to check its value |
| --- | --- | --- |
| Understand the cause | An explanation using two files with the same order numbers | Can the reader explain which row would be dangerous to delete? |
| Finish the task today | Instructions with a sample file, an action, an expected row count and a way to undo the change | Can the reader do it with their own example? |
| Find out whether a change affects them | A news item with the date, versions and condition that changes the result | Did the reader correctly identify what they need to do? |
| Choose how to work | A comparison with the familiar approach on the same task, including the cost of checking the result | Does the choice change once the limits and cost of a mistake are clear? |

An explanation can solve the entire problem without asking anyone to install a product. A series needs another question worth answering in its own right. If readers keep returning for the same clarification, first fix the original piece and check whether they found the answer.

## 2. The promise of an article

### What gets attention and what stays in memory

In [Shulman, Markowitz and Rogers, studies 1–4](https://pmc.ncbi.nlm.nih.gov/articles/PMC11152133/pdf/), simpler headlines were chosen more often in field comparisons of news and in a task for general readers. The selection result was less conclusive among professional writers and journalists. A difference in statistical significance alone cannot establish a difference between the groups. Field variants could differ in several ways at once. Enjoyment and accurate understanding of the article remain separate questions.

In [Ecker and colleagues, experiment 1](https://www.emc-lab.org/uploads/1/1/3/6/113627673/ecker.2014.jepa.pdf), 51 undergraduates read four short pieces. A headline could accurately report a short-term increase while obscuring a long-term decline. For factual pieces the mean proportion of correct memory responses was 0.46 with misleading emphasis and 0.58 with consistent emphasis. For opinion pieces the difference appeared in readers' inferences, with similar memory scores.

For our fictional update, “Imports no longer create duplicates” promises too much if the test covered just one kind of retry. “Resubmitting the same file now skips orders already accepted” gives readers a prediction they can check. If this holds only within a single shop, they need that condition before acting. Check where the sentence ends when the display cuts it short.

Two questions can guide the edit. From the headline alone, what result does a reader expect? After reading, how would they handle a different shop? If the expectation starts out wrong, revisit the headline or preview. If the expectation is right but the new case trips them up, check the example and where the explanation says the rule stops applying.

### What belongs next to the claim

In [Center for Media Engagement experiments](https://mediaengagement.org/research/building-trust/), a box about the reporting process improved one of 12 trust ratings in a test with a fictional publisher and 11 of 12 in a test with real news brands. In [another study by the same group](https://mediaengagement.org/research/behind-the-story-cards/), most participants missed the embedded card and the study found no significant change in trust. These comparisons cannot isolate placement as the explanation for the difference.

When a qualification changes what readers should do, put it next to the advice. A link can carry the full calculation. Readers who skip the explanation still need to know which orders the advice applies to.

## 3. How the top hundred changes

Suppose an editor wants to study the hundred technical articles with the most comments. How many would they find by picking the hundred with the most likes?

**Between 13 and 23** in our [Qiita](https://qiita.com/api/v2/docs) snapshot. It contains 20,202 distinct articles across 17 primary tags published from December 1, 2025 through November 30, 2026 UTC. Counts were captured on December 26, 2026. Coverage varied by tag over time. Articles with no reactions were included.

| Signals on an article | No comments | With comments | Total |
| --- | ---: | ---: | ---: |
| Both a like and a save | 4,480 | 544 | 5,024 |
| A like without a save | 4,038 | 348 | 4,386 |
| A save without a like | 1,395 | 38 | 1,433 |
| Neither | 9,180 | 179 | 9,359 |
| Total | 19,093 | 1,109 | 20,202 |

The article in hundredth place by likes had 59. Exactly 100 articles met or exceeded that count. For comments, a large tie straddled the cutoff.

| Comments | Articles | Also in the top hundred by likes |
| --- | ---: | ---: |
| More than 3 | 88 | 13 |
| Exactly 3 | 89 | 10 |

There are 79 candidates outside the top hundred by likes for the last 12 places. Fill all 12 from that group and the overlap stays at 13. Include all 10 matches from the tie and it reaches 23. These are exact bounds under different resolutions of a tie. They say nothing about sampling uncertainty.

If time permits, take the whole group at the cutoff. That means reviewing 177 articles for comments. For saves, the threshold is 42, reached by 102 articles, of which 79 are in the top hundred by likes. If there are exactly 100 places, specify a tie breaker in advance and record the result.

**What an editor would miss.** Requiring a like excludes 1,433 articles that somebody saved. Requiring a comment excludes 8,518 articles with likes. To study useful discussions, open the threads and distinguish clarification, objection, confirmation and reported use. A save makes it possible to return. The data do not show whether anyone did.

## 4. Comparing editorial choices

An established author or an older article may have had more chances to attract a reaction. How often do likes and saves point to the same article among similar pieces by one author?

Among 20,019 titles containing Japanese script, we grouped articles by author key, primary tag, genre label and month of publication in UTC. We kept the closest eligible pair in time for each author. Ties went to the earlier starting time, then to article identifiers. Reactions played no role in selecting pairs.

| Condition | Pairs | Same leader | Different leaders | At least one tie |
| --- | ---: | ---: | ---: | ---: |
| Same month | 1,385 | 332 | 42 | 1,011 |
| Same ISO calendar week in place of month | 992 | 211 | 20 | 761 |
| Same month and update time equal to publication time for both articles | 763 | 159 | 19 | 585 |

Among the 374 pairs with no ties the leaders usually agreed. Yet in 1,011 pairs at least one counter could not pick a leader at all. Both articles could have scored zero. The rows overlap.

**What changes with presentation.** For 14,679 articles in the extended sample we have information on presentation. For each feature we selected the closest pair again using the monthly rule, requiring that only one article have the feature. This time the outcome is at least one reaction of the specified kind. In each cell the first number counts pairs where only the article with the feature received a reaction, the second where only the article without it did. The remaining pairs had the same outcome.

| Feature in the captured version | All pairs | Like | Save | Comment |
| --- | ---: | ---: | ---: | ---: |
| Digit in the headline | 462 | 64 / 63 | 58 / 61 | 15 / 13 |
| Headline framed as a question | 164 | 19 / 23 | 22 / 21 | 9 / 4 |
| Image | 296 | 46 / 42 | 43 / 44 | 11 / 7 |
| Command and result | 181 | 28 / 27 | 28 / 24 | 4 / 6 |
| Call to action | 359 | 49 / 49 | 48 / 52 | 11 / 13 |

Comparing articles with and without images, the difference in the share saved at least once is `(43 − 44) / 296`, about −0.34 percentage points. Requiring update and publication times to match for both articles leaves 119 pairs with 18 wins against 13. The direction changed along with the sample. Matching timestamps cannot recover the page a reader first saw.

These are exploratory comparisons. An automatic label detects the presence of an element. It cannot tell us whether this particular picture helps someone spot an error. We lack impression counts, and the task itself may have influenced the presentation. Small differences cannot establish equal effectiveness.

| Editorial choice | When the element has a testable purpose | Possible failure |
| --- | --- | --- |
| Include a number | Readers can see the baseline, unit and conditions of comparison | A percentage without the original count hides the scale |
| Add a screenshot | Readers can distinguish a processed file from a pending one | A decorative picture pushes an important limitation out of view |
| Show a command | It comes with safe input and a way to recognize the right result | A command that exits successfully with the wrong row count creates false confidence |
| Ask for a reply | Readers know what observation would help resolve a specific issue | Asking for a whole spreadsheet could expose someone else's data |

## 5. Judgments after reading

### What a like might mean

In [Shin and colleagues' study](https://doi.org/10.1177/14614448241228851), readers and journalists rated US news on jobs and vaccination. The researchers linked survey responses to Facebook reactions by article. This link cannot tell us which respondent liked a post. The accuracy rating captures a reader's impression. Expected popularity includes judgments about whether other people would want to share the story.

For our reanalysis of the data linked in notes 2 and 4 of the paper, we took 565 articles with platform measures and ratings from both groups. The following results use readers' ratings. We averaged available scale items for each respondent, then respondent scores for each article. We formed all pairs within a publisher's page and topic label. Across 92 groups there were 2,053 pairs. For each comparison we excluded ties on either the rating or the counter.

| How often did the higher-rated article get more likes? | Matches | Share |
| --- | ---: | ---: |
| Perceived accuracy | 990 of 1,979 | 50.03% |
| Expected popularity | 1,149 of 1,981 | 58.00% |

One page with ten articles on a topic can contribute 45 pairs. A page with two articles contributes just one. For comments and expected popularity, 58.30% of pairs agreed. Computing a proportion for each of the 63 pages with comparable pairs and then giving the pages equal weight yields 50.84%. One article can appear in many pairs. Counting these as independent votes would be a mistake.

To find out **whether readers approved of an article**, ask people who read the same version separate questions. What helped? What do they disagree with? Who would they recommend it to and with what qualification? Include people who left no public reaction. Report how many received the question and how many answered. A voluntary survey after reading still leaves the views of nonrespondents unknown.

Suppose 100 people read the same version of an article. Of the 25 who answered, 18 would recommend it and the other 7 would decline. That gives 72% among respondents. Across all 100 readers the proportion could be anywhere from 18% to 93% without assumptions about the 75 who stayed silent. This is a fictional example. An editor would learn more by asking what stopped the seven from recommending the piece than by announcing that 72% of readers approved.

### Was the answer on screen?

[Gooding and colleagues, section 3](https://aclanthology.org/2021.conll-1.30.pdf) studied scrolling while people read English texts at two levels of difficulty. The authors excluded entries with no scrolling or where the reader did not reach the midpoint. This left 518 participants. For a different question we used all 598 rows of the [public scrolling dataset](https://github.com/siangooding/readability_scroll). We analyzed the levels separately.

For each of three answer-bearing passages, we looked for a moment before the questions when at least half the passage's height was on screen. Passages could appear at different times. There was no minimum duration.

| All three passages visible | 0 correct answers | 1 | 2 | 3 | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Easier text | 121 | 156 | 100 | 63 | 440 |
| Harder text | 127 | 157 | 81 | 53 | 418 |

Even at a 90% visibility threshold, there were no correct answers in 114 of 412 and 109 of 363 cases respectively. A scrolling log can establish that the answer could have been seen. It cannot establish gaze, attention or the reason for an error. We excluded reading time because the two duration fields agree in all 598 rows of the public file.

An early exit from a help page may be a success. The reader found the line they needed in the first paragraph and returned to work. Ask what action they chose and why. Change the input to check whether the knowledge transfers to a different task.

## 6. Venues and retellings

### Eligibility before reach

A venue may have separate conditions for authorship, format and submission. For example, on December 28, 2026 the [Show HN guidelines](https://news.ycombinator.com/showhn.html) allowed work the author built that readers can try, as well as a sample chapter from a book. An ordinary blog post was ineligible for that section. The [general Hacker News guidelines](https://news.ycombinator.com/newsguidelines.html) limited self-promotion and prohibited generated text in posts, generated or AI-edited text in comments and solicitation of votes or comments. Check the rules in effect when deciding.

An author may have permission to draft a piece while someone else approves publication on the project's behalf. Establish who can prepare the text, submit it for review and publish it. Find out whether the message itself must disclose an affiliation. Potential reach cannot make an ineligible format acceptable.

### What reached the reader

Compare three items from the [December 5, 2025 digest](https://selfh.st/weekly/2025-12-05/) and one from [December 12](https://selfh.st/weekly/2025-12-12/) with the releases they link to. These examples illustrate different ways of shortening a story. They cannot estimate the publication's error rate. The pages may have changed since publication.

| Original source | What the short item conveys | What to check before acting |
| --- | --- | --- |
| [Maxun 0.0.28](https://github.com/getmaxun/maxun/releases/tag/v0.0.28) | The Docker image shrank by about 79% | The release describes a drop from 1.2 GB to 247 MB for the backend image. It gives no such figure for the entire distribution. |
| [Fireshare 1.3.0](https://github.com/fireshare-app/fireshare/releases/tag/v1.3.0) | The transcoding item says `AVI` | The release says `AV1`. The distinction matters when choosing a format. |
| [Docs 4.0.0](https://github.com/suitenumerique/docs/releases/tag/v4.0.0) | Comments and the new interface are mentioned | Anyone with a custom palette should check the changes to color tokens. |
| [Endurain 0.16.0](https://github.com/endurain-project/endurain/releases/tag/v0.16.0) | The text makes clear that MariaDB support has ended | The release points to PostgreSQL. Read the migration instructions before upgrading. |

Imagine only one sentence survives. Can the reader still identify what changed, the version, the important condition and the action to take if affected? A link can supply the details. Multiple retellings of one announcement show that the news spread. For independent verification of the result, look for the next author's own observations.

### When an error has already spread

In [The Corrections Dilemma, table 1](https://www.cambridge.org/core/journals/journal-of-experimental-political-science/article/corrections-dilemma-media-retractions-increase-belief-accuracy-but-decrease-trust/A6A9A16D97F22E1CA22B051D215E752B), a publisher's retraction of a false story, compared with no correction, increased belief accuracy by 0.86 points and reduced trust in the publisher by 0.11 points on four-point scales. The researchers measured the immediate response to a simulated feed. The longer-term effect on reputation remains unknown.

For a mistake in the import instructions, correct the source within your authority. Identify the affected versions, explain how to check orders already imported and notify people who distributed the earlier version. Check copies in help pages, emails and saved templates. Publishing a correction and getting people to use the corrected instructions require different evidence.

## 7. Reading the discussion

In selected Show HN threads from December 1, 2025 through December 18, 2026 we looked for visible replies in the first 168 hours. The 4,824 threads combine targeted samples on skills, planning and projects linking to GitHub with a random pilot sample. These rates describe the selection. They cannot forecast the response to an arbitrary project.

| Observation in a thread | Threads with the signal / with known outcome | Unknown |
| --- | ---: | ---: |
| Reply from another account, including nested replies | 1,216 / 4,821 | 3 |
| Substantive first such reply | 708 / 4,815 | 9 |
| Praise in the first reply | 593 / 4,813 | 11 |
| Report of an attempt anywhere in the thread, including failed access | 153 / 4,817 | 7 |
| Report of an operation inside the product and its outcome | 103 / 4,814 | 10 |
| Operation on one's own data or task under the strict definition | 60 / 4,813 | 11 |

Each row has its own denominator. Events overlap and the criteria involved different checks of the messages. Dividing 60 by 153 would give a misleading success rate. A failure is an outcome of an attempt too. Readers who did everything silently remain invisible.

In 1,216 first replies from another account we coded praise, a specific question, a reasoned objection or failure, and an actionable suggestion separately. Each label required agreement between two readings. Any of the last three made a reply substantive. Of the 593 replies with praise, 288 were substantive, including 106 with an objection or failure. Allowing one reading to establish each of the two labels raises the latter count to 119. A different account alone cannot establish independence from the project.

**The response depends on the substance.** For a reproducible error, identify the affected version and a safe way to check. If personal information is involved, explain publicly how to use a minimal anonymized example or where private contact is permitted. If you have an affiliation to disclose, keep it in the message readers will see. Authors and moderators may have different permissions.

In [Matias's experiment, tables 1 and 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6525516/), announcements of rules were randomly assigned across 2,190 science discussions. Newcomers' probability of complying rose by more than 8 percentage points and their participation rate rose by 70% on average. Moderators also had more comments to remove. If the aim is to reduce workload, count interventions and time spent alongside the violation rate. The experiment measured removals.

[Open Source Guides](https://opensource.guide/building-community/) suggests labeling tasks accessible to newcomers. [CHAOSS](https://www.chaoss.community/kb/metric-new-contributors/) shows how to define a first contribution to a project. These are practical guides. To assess a particular invitation, separate first contact, accepted work and subsequent independent participation.

## 8. Participation and timing

We compared two six-month periods in eight Show and tell categories on GitHub Discussions. The first includes threads opened from December 1, 2025 through May 31, 2026, the second from June 1 through November 30, 2026 UTC. Each thread had 168 hours of follow-up, including those at period boundaries. External replies excluded the original poster and team members as identified in the data. A prior contribution alone did not exclude a respondent.

| What we counted | December–May | June–November |
| --- | ---: | ---: |
| Threads | 180 | 683 |
| Threads with an external reply | 24 | 129 |
| Distinct repository and responding account pairs | 23 | 65 |
| Expected number of such pairs at equal thread volume within each repository | 21.44 | 23.11 |
| Same calculation excluding the repository with the largest increase in threads | 20.44 | 16.38 |

People had more opportunities to reply. To equalize these opportunities, take the smaller thread count for each repository across the two periods, giving 173 threads per period. Suppose there are `n` threads. We sample `m` uniformly without replacement. If an account replied in `k` threads, the probability of seeing that account at least once is `1 − C(n−k,m) / C(n,m)`. Here `C` counts combinations and is zero if the requested sample is impossible. Summing the probabilities gives the expected number of distinct pairs. Removing `openai/codex`, where threads rose from 36 to 375, leaves 137 threads per period. This was the largest increase in the sample.

The difference shrank considerably and changed sign when one repository was excluded. Neither calculation tells us how many people had just discovered the product. We can now discuss publication volume separately from breadth of participation at equal opportunity to reply.

**Timing.** In the same archive we identified 49 pairs of posts close in time in different repositories where two readings confirmed the same event. At least one external reply appeared in 11 of 21 pairs posted up to 60 seconds apart, 8 of 19 separated by 61–3,599 seconds and 0 of 9 separated by an hour to less than a day. All 11 fast pairs with a reply involved the same repository. The 6 fast pairs without it drew no replies. In none of the 49 pairs did a visible external reply precede the second post.

This comparison gives no reason to recommend simultaneous publication across the board. To test the incremental value of a second venue, compare the first alone against both. To test order, keep both venues, the budget and the overall window fixed while varying the sequence. To test the value of feedback, record which reply arrived before the second post and what changed in response. Adding reach across overlapping audiences counts some people twice.

## 9. First use and independent use

### What counts as working independently?

[Van der Meij and Lazonder, method and table 2](https://ris.utwente.nl/ws/files/6853553/Meij93assessment.pdf) compared two word-processing manuals. Participants with the minimalist manual successfully completed an average of 10.9 simple tasks against 8.1 in the control group. Five additional complex tasks were unfamiliar and had no ready-made instructions in the manual. Almost nobody solved them. Several features of the manuals varied together. The study could not isolate the effect of brevity.

For an import demonstration, walk through one example and supply a second file. This time orders from different shops share a number. Before the trial, identify which rows should survive. Check the actual rows, their keys and amounts. The right total can hide a missing order and a second order recorded twice.

If a colleague takes over, compare the original assignment, the saved result, what the recipient saw and their first action without prompting from the author. Different failures need different remedies. If saving the record dropped a condition, another tutorial cannot restore it to existing records. If the condition is visible but people apply it incorrectly, a counterexample may help. When measuring repeat use, show who has already had another opportunity. Keep the original group for the overall effect as well.

### How selecting for first success changes the sign

In [Wikimedia's Add a Link experiment](https://analytics.wikimedia.org/published/reports/growth/add_a_link_enwiki_ab_test_report.html), newcomers to English Wikipedia were randomly assigned access to a task or the control condition. We use the `mobile` rows of the group size, activation and retention tables. Platform was determined at registration. Edits could come from any device. The first outcome required an article edit within 24 hours that was not reverted within 48 hours. The second also required a qualifying result in the subsequent two-week window as defined in the report.

| Question | Access | Comparison | Difference in percentage points |
| --- | ---: | ---: | ---: |
| Who made a first qualifying edit among all assigned? | 508 / 2,948 | 4,155 / 32,242 | +4.35 |
| Who made both among all assigned? | 92 / 2,948 | 972 / 32,242 | +0.11 |
| Who made both among those with a first qualifying edit? | 92 / 508 | 972 / 4,155 | −5.28 |

The last two rows use identical numerators. The offer may have changed who succeeded at the first step. Comparing only these people no longer preserves the original random assignment. The negative difference in the last row cannot establish harm to retention.

The table pools periods in which the allocation to treatment rose from 2% to 20%. This is a descriptive calculation. For an effect estimate compare groups within periods and use common period weights. To learn whether a reminder after first success helps, it could be assigned separately among those who have already succeeded.

## 10. Incremental results and costs

In the [Hillstrom experiment](https://www.tensorflow.org/datasets/catalog/hillstrom), 64,000 customers with a purchase in the previous 12 months were randomly assigned to two email campaigns or a group with no email. The labels refer to merchandise. Visits, purchases and spending were measured over the next two weeks. Here is our calculation from the [observation table](https://github.com/W-Tran/uplift-modelling/blob/master/data/hillstrom/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv).

| Assignment | Customers | Visited | Purchased | Spending, US dollars | Mean per assigned customer, US dollars |
| --- | ---: | ---: | ---: | ---: | ---: |
| No email | 21,306 | 2,262 | 122 | 13,908.33 | 0.653 |
| Mens | 21,307 | 3,894 | 267 | 30,311.69 | 1.423 |
| Womens | 21,387 | 3,238 | 189 | 23,038.11 | 1.077 |

Compared with no email, mean spending was about 0.770 and 0.424 dollars higher per assigned customer. People who never visited the site stay in the calculation. The email itself could have affected visits. For uncertainty, the original reanalysis used the difference in means plus or minus `2.64 × √(s₁²/n₁ + s₀²/n₀)`, where `s²` is the sample variance of spending and `n` is group size. The intervals were 0.386 to 1.153 and 0.080 to 0.768 dollars. This normal approximation uses a Bonferroni adjustment for six comparisons against the control (two emails and three measures). The adjustment aims to limit the probability of at least one false positive across the comparisons to about 5%. The approximation assumes independent customers and can be imprecise with highly skewed spending.

For illustration, suppose a quarter of incremental sales remains after variable costs. That leaves about 19 and 11 cents per person respectively before paying for the mailing. This is a scenario. The calculation lacks actual margins, returns, unsubscribes and displacement of future purchases. It does not test the two emails against each other.

A free project could use time saved instead of money. If preparing an example takes half an hour and **one additional** reproducible report saves 10 hours, the break-even increase in expected reports is `0.5 / 10 = 0.05` per publication. In a model with at most one report, that is 5 percentage points. At a value of 50 hours the threshold falls to 1 point. These values show how cost changes the decision. They do not predict the response.

## 11. Checking the conclusions

### How the technical publications were selected

* **Qiita.** The first pass on `AgentSkills` and `ClaudeCode` retained 5,523 articles. Another 14,679 came from `MCP`, `VSCode`, `GitHubActions`, `Docker`, `Codex`, `GitHub`, `Rust`, `Go`, `Unity`, `TypeScript`, `PowerShell`, `Git`, `React`, `Linux` and `AWS`. We used chronological API pages, up to 14 pages of 100 records per tag in the extension. We removed partial months at the retrieval boundary and duplicate identifiers, retaining the first tag in selection order for overlaps. Coverage for `ClaudeCode` ran from July through November 2026, for `AWS` only November. Comparing total reactions across tags would mix differences in time and interest.
* **Show HN.** We combined samples by thread identifier. For discussion we took the first visible reply from another account in the window. For attempts we considered replies at different depths. The strict check for an operation with an outcome covered 1,090 candidates and a sample of 500 other messages. A negative label cannot guarantee that no rare attempt was missed.
* **GitHub Discussions.** Eight of 20 preselected repositories had the relevant category. Of 1,383 accessible threads, 863 fell inside the year. Section 8 includes all threads in the window, including questions and unanswered threads. For the timing comparison, we took the closest pair of posts in different repositories linking to the same address. We then retained pairs less than a day apart with confirmation that they concerned the same event.

### What readers can reproduce

| Material | What you can check | Limit |
| --- | --- | --- |
| Qiita, Show HN and GitHub Discussions | We give sampling boundaries, definitions, aggregates and calculation methods. The tables let readers check sums, list overlap and the effect of ties. | We do not distribute the original snapshots or individual reply labels. Current listings cannot reconstruct earlier counts or missing records. |
| News and reader ratings | [Shin and colleagues](https://doi.org/10.1177/14614448241228851) describe the scales and access to the data. Section 5 gives the procedure for comparing pairs. | Agreement in rank within a pair answers a different question from the model coefficients in the paper. |
| Scrolling and answers | In `scroll_readability_dataset.csv`, work separately with the prefixes `elementary_` and `advanced_`. In the prefixed `reading_span_visibility` field, find labels `A1`, `A2`, `A3` meeting the visibility threshold. Group rows by the corresponding `score` field. | Visibility excludes the question phase. We did not apply the authors' filter for their main analysis. |
| Change in access | In the Wikimedia tables, divide the number of people meeting the criterion by the size of the relevant group. For the third row use the number with a first success. | Conditions on participation after assignment can change the composition of the groups. |
| Email | Group Hillstrom rows by `segment` and sum `visit`, `conversion` and `spend`. Sum money in cents and round the difference in means only at the end. | The finding is limited to past buyers and the observation window. |

The SHA-256 checksums identify the versions of the source files.

| File | SHA-256 |
| --- | --- |
| [Scrolling](https://raw.githubusercontent.com/siangooding/readability_scroll/main/scroll_readability_dataset.csv) | `2bd95fc961d45e5b1180441d0de559c72089d0ca6644f3cd99a67bf2c66ae593` |
| [Email](https://raw.githubusercontent.com/W-Tran/uplift-modelling/master/data/hillstrom/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv) | `27bab8c5d3669f26ec08ebb50a0a78317542f29501156f2e2af6781fab4cd7e2` |

### What would change the decision?

* **Article.** If readers correctly predict the content but fail on a new case, first check how the text explains the boundary. If they succeed yet hesitate to recommend the piece, ask why separately. Approval and learning can diverge.
* **Venue.** If a few regulars account for the conversation, find out whether they help solve the problem. That audience may be valuable for expert feedback. Reaching new readers requires evidence of first contact.
* **Product.** To test the contribution of a presentation choice, compare it with a feasible alternative under the same eligibility rules, time window and observation method. Where possible assign variants before people decide to try. Report unknown outcomes, support costs and consequences of mistakes separately.

Each conclusion calls for its own observation. If readers chose an article, we can study their choice. If they explained a condition, we can check understanding. Independent use calls for an observable result on a task where the correct answer was not shown in advance.
