# What can the difference establish?

## Specify the decision

Write down the change, eligible population, ordinary alternative, outcome,
window and smallest difference that would alter the decision. Include
harm that would rule out a choice. Distinguish the effect of offering
something, the result among those who saw it and what happened to users
who completed a step. They need different evidence.

A program can request a feature flag before a person sees the interface.
Trace assignment, delivery, actual exposure, action and result separately.
Check timing, duplicate events, missing logging and whether both alternatives
had the same chance to record an outcome.

## Inspect the comparison

**Assigned alternatives.** Identify the unit of assignment, actual allocation
rules, eligibility and predeclared analysis. Keep the assigned groups even
if some people did not participate. Inspect unexpected group sizes, phased
rollouts, crossovers, missing outcomes and effects between groups. If odds
of assignment changed, compare within periods and use common weights for
the target population. Do not treat many events from one assigned team as
independent assignments.

**Selected alternatives.** Look for a plausible comparison group and the
history before the event. What predicted the choice? Inspect prior trends,
other simultaneous changes, outcome-dependent selection and reverse timing.
A comparison on a date before the event or an outcome it should not affect
can reveal bias. Passing these checks cannot prove the absence of bias.
State the assumption needed for attribution. If it is unsupported, report
the association and a competing account.

**Existing experiments.** Match the exact intervention, audience, delivery
and outcome. Check the original design, denominators, deviations, uncertainty,
adverse effects and whether reports reuse the same data. Borrow a relevant
decision or challenge. Avoid transferring a numerical lift to a different
task or treating a team's success story as a controlled comparison.

## Work through a reversal

In an illustrative trial, each group starts with 100 people. In the new
group, 60 complete a first task and 18 also complete another. Under the
old method, 30 complete the first and 12 also complete another.

- Among everyone assigned, the two-success outcome is 18% against 12%,
  a difference of six percentage points.
- Among those who succeeded first, it is 18/60 against 12/30, or 30%
  against 40%. The first task can change who qualifies for this comparison.

The second result does not show that the change harmed the same people.
The first describes the assigned comparison. Check assignment integrity,
follow-up and uncertainty before recommending adoption. Small differences
with wide uncertainty may support several decisions.

## Decide whether to continue

Match uncertainty to the assignment unit, pairing, dependencies and
sampling design. Give group sizes, absolute difference and plausible
values for the measured period. Uncertainty about later periods is a
separate question.

For two independent groups with one binary outcome per unit and enough
successes and failures in each (a common check is at least ten of each),
a rough 95% interval uses the observed proportions p and q, group sizes
m and n, and a normal approximation.

    difference = p − q
    margin = 1.96 × sqrt(p × (1 − p) / m + q × (1 − q) / n)

Subtract and add the margin before converting to percentage points.
Use an available calculator when permitted. Do not apply this shortcut
to paired observations, clustered assignments or sparse outcomes.
Distinguish exploratory cuts from planned outcomes. Account for repeated
looks and multiple comparisons when material. Lack of a clear difference
cannot establish equivalence without a defensible tolerance and adequate
precision.

Subtract what the usual route would cost over the same period. Include
preparation, support, displaced work, corrections, cancellations and harm.
Estimate the **additional** useful outcomes compared with that route.
Six extra hours and three observed successes cost two hours per observed
success. If only one was additional, that is six hours per additional
success. With none, report the time and zero gain. Never divide by zero.

Example. A mailing costs $600 per 1,000 readers. Each can order once.
At $10 per order, break-even requires 60 extra orders, or six points.
Random assignment gives 220 buyers among 1,000 with the mailing and
200 among 1,000 without it. The gain is two points. The formula above
gives a margin of 3.57 points. Even the top of the approximate 95%
interval (−1.57 to +5.57 points) falls short of six. Decline the mailing.

At unknown prices, the observed 20 extra orders would need to pay
for 1,000 mailings. With no gain this outcome cannot cover any added
cost. Check the threshold by substituting it into the original totals.

Respect harm limits. A public explanation may be judged by errors
prevented without assigning a price. If the choice changes across
plausible values, identify the smallest missing observation that could
settle it. Avoid an experiment when the evidence already decides.
