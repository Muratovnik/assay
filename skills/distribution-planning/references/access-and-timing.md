# Access, timing and follow-up

## Contents

- [Can the reader reach the work?](#can-the-reader-reach-the-work)
- [Pick the sequence](#pick-the-sequence)
- [Check a calendar](#check-a-calendar)
- [Check the longer path](#check-the-longer-path)

## Can the reader reach the work?

Start from both a likely task query and the exact name. Check locale,
client, visibility to a new visitor, filters, pagination and whether a
directory mirrors another source. Try the linked path to the claimed
version. State which steps you could actually verify.

For software, distinguish search results, listing owner, default version,
resolved dependency, installed version, restart or enabling step and the
first useful operation. Check a fresh path and an upgrade if both matter.
A page can be current while an index or installed copy is stale. A download
may belong to an automated build. Inspection of an entry grants no install
authority. When execution is unavailable, mark the last confirmed step.

For an article, check what the reader receives through search, previews,
syndication and the canonical page. A cropped chart can lose its time base.
Keep the qualification in text near the claim. When a fact changes, trace
every consequential copy, including the places a search still sends people.

## Pick the sequence

Start from the last useful moment for the reader. Place each preparation,
submission, review period, publication and expiry on the same timeline.
Check embargoes, exclusivity, availability and capacity for replies.
Keep one dated source for the underlying facts.

For a fixed deadline work backward through each required step,
including checks on the live release. Test the longest delay against
the deadline and the earliest possible release against any embargo.
If a deadline is missed, remove the option before ranking.

For each restriction identify the act it covers. For example, a
gallery requires the first public showing and six hours alone. A
private upload to a second venue can close at 08:00, before the
09:00 premiere. If the upload stays private and the agreement
allows it, submit in time and show the second copy at 15:00 or
later. An exclusive submission rule could forbid that same plan.
Check what is already public when an exclusive period starts.

| Situation | A reasonable choice | What would reverse it |
|---|---|---|
| A short-lived event and distinct audiences | Coordinate permitted coverage around actual availability | An exclusive submission or lack of support capacity |
| An uncertain trial or overlapping communities | Use one well-matched route, resolve obstacles, then adapt | A deadline would make the second appearance useless |
| A recurring question with a durable answer | Improve the maintained destination and its entry points | A significant audience cannot reach it there |
| A promised result cannot be shown | Wait, or narrow to a verified finding | A working example becomes available to the intended reader |

For each selected route, name who handles questions, the expected delay,
the check for actual appearance and the stop condition. A severe error,
unsafe example or changed rule can call for correction before further
distribution. A calendar full of posts is no substitute for that decision.

Compare additional readers or useful replies over equal time, including
preparation, duplicate questions and follow-up. For two routes with 80
and 50 distinct eligible people in the same period, 20 in both means
80 + 50 − 20 = 110 potential readers. With no overlap data, the range
is 80 to 130. If at least 20 appear in both, between 20 and 50
can overlap, so the range narrows to 80–110. This limits possible
reach. None of these counts proves reading. Match
people and definitions before combining counts. With more routes,
pairwise overlaps alone can miss people counted in three or more lists.
A fast pair of posts by a prominent author cannot isolate the effect
of simultaneous publication.

## Check a calendar

Start with the candidate list and constraints from the brief. If asked
to pick two venues, show which you considered and why those two win.
The rest need no dates. If you introduced a cap yourself, compare the
result with the cap lifted. For example, a pilot on one forum leaves
two newsletters unused. Would adding the letters bring enough distinct
readers this month to justify answering replies there? Without comparable
figures and audience overlap, maximum reach remains a hypothesis.

For full coverage match each eligible item and venue to exactly one
dated placement, deferral or justified exclusion. Review the reasons
against the rules. Check changes of date separately. For a series, read
the first piece each audience gets. An overview elsewhere cannot prepare
those readers, and a piece coded first can still assume prior knowledge.

For one outcome per pair and day-level dates, run
`python scripts/calendar_check.py expected.csv actual.csv` from this skill
with Python 3.11+. Use UTF-8 CSV. Keep the approved list and permitted
outcomes independent of the schedule. For example, use this list

```csv
item,venue,feed,rank,allowed,date
intro,forum,members,1,scheduled,2030-05-01
demo,forum,members,2,scheduled|deferred,
demo,digest,subscribers,,scheduled|excluded,
```

and export every outcome from the version being checked.

```csv
item,venue,status,date,reason
demo,digest,excluded,,No video accepted
intro,forum,scheduled,2030-05-01,
demo,forum,deferred,2030-06-01,Review queue
```

Use `YYYY-MM-DD` on a common clock. Leave an unfixed expected date blank.
A deferral needs a new date
and reason. An exclusion or explicit pilot `remainder` needs a reason
and no date. Allow `remainder` only in a pilot. Assign positive ranks
where order matters. Within a feed, lower ranks must appear on earlier
days. Leave unordered items unranked. For same-day sequences use actual
times in the project check. Verify prerequisites separately if a piece
can be omitted.

Exit 0 confirms these structural checks on supplied rows, 1 reports
conflicts and 2 means invalid or missing input. Check source completeness,
permission, reasons, timing constraints and actual content separately.

## Check the longer path

A submission can be rejected, accepted, published late, linked under a
different title, revised or removed. Verify the published version. Separate
a copied announcement, independent coverage and an independent trial.
Keep unanswered submissions apart from confirmed rejections. Compare
eligible submissions under the same editorial rules and follow-up window.

For search over time, follow both the question across pages and the page
across queries. Check address changes, redirects, index coverage, privacy
thresholds, missing days and time zones before interpreting a fall. Use
total clicks divided by total comparable impressions, when positive.
Averaging daily rates weights a quiet day the same as a busy one.

Compare complete periods, match season and use similar unchanged pages
if possible. A page missing from a thresholded export can reappear. Check
whether readers can find the correct answer and act on it. If access works
and the topic has changed, return to the editorial decision. Traffic alone
cannot show that a revision helped.
