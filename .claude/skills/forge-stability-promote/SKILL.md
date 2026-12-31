---
name: forge-stability-promote
description: Deliberately promote a capability to a higher stability level (prototype, alpha, beta, ga) in a repository that has Docqet, implementing only the delta the target level requires and recording the new level last.
disable-model-invocation: true
---

# Promote a Capability

The user's request is the input. It names the capability and the target
level, and may name an effort and when to review, for example "promote
room-booking to alpha", "promote room-booking to beta, high effort", or
"promote room-booking to alpha, no review". The effort is `low`, `medium`, or
`high`, and sets how much the stability reviews cover, as the
`forge-stability-review` skill describes. Without one, use `medium`.

The review choice is `review both`, `review before`, `review after`, or
`no review`. Without one, use `review both`: a review before the work finds
what the target needs, including shortfalls nobody has written down, and one
after verifies they're fixed. The rubric alone counts any outcome nothing
written affects as met, so a review that skips the code before the work sees
only the gaps already recorded.

Promotion increases engineering investment only enough to satisfy the next
deliberate commitment. It happens only when a person asks for it.

## Needs Docqet

A capability's level, and what each level expects, live in Docqet (see
forge's `AGENTS.md`, "Where intention lives"). Look for a `docqet.yaml` at the
working directory or above it, within the repository. If there isn't one,
stop and say promotion needs Docqet: the repository can adopt it with
`docqet init` and `docqet kit`.

The `docqet-docs-maintain` skill's stability reference, "Promoting a
capability", is the procedure. Follow it. This skill adds forge's review, the
shape of the delta, and its approvals around those steps, and doesn't restate
them.

## 1. Confirm the capability and levels

Confirm the capability, its current level, and the target, as the kit's
first step says. If the target isn't above the current level, stop: this
isn't a promotion. A skip covers each level in between, and never beyond the
target, so confirm it's intended.

If the capability plainly isn't ready for the target, such as a shape that's
still changing, say so before going on. A move to Beta or GA changes what the
client relies on, so the client should have agreed to it. If the user hasn't
said they have, note it in the delta.

## 2. Review against the target

With `review after` or `no review`, skip this review. The delta comes from
`docqet rubric --for capability:<id> --to <target>` alone: the outcomes the
gaps, tradeoffs, and decisions it lists affect, including those on the
components and mechanisms the capability relies on.

Otherwise, run the `forge-stability-review` skill, in a subagent if your agent
can run one, otherwise yourself. Give it the capability, the current level, the
effort, and tell it to review against the **target** level, using
`docqet rubric --for capability:<id> --to <target>`. At low effort, a smaller,
cheaper model is fine for it, if your agent lets you choose. Its REQUIRED NOW
findings are what the target requires. Its UNNECESSARY NOW findings exceed even
the target. The gaps on the components and mechanisms the capability relies on,
which the rubric's `--for` output and `docqet touches` show, are part of the
delta when they affect an outcome the target expects.

## 3. Present the delta

Before changing anything, present:

```
Capability: <id>
Current stability: <level>
Target stability: <level>

What changes are required:
- <change>: which outcome of the target it meets

Proposed as gaps instead:
- <outcome left unmet for now>: close later | accepted as a tradeoff, and why;
  with its impact, likelihood, and reach

Not reviewed:
- <outcome of the target nobody has checked>: the check or measurement that
  would settle it

Where it breaks down (Beta and GA, from the review):
- <what>: about <amount>, today <count>, <how it's known>
Are these far enough off for what you expect?

What we are intentionally NOT doing yet:
- <tempting work that belongs to a later level, or is speculative>

Gaps that remain acceptable at <target>:
- <gap already written in Docqet>
```

Without a review in step 2, say the delta covers only what's written in
Docqet, so it can miss shortfalls nobody recorded, and list every outcome
nothing written affects under "Not reviewed".

Take the quick checks under "Not reviewed" that you can, such as timing one
query, and leave the rest for the user. Don't run load tests here:
`forge-test-qa` does that, as far as the level and effort call for it.

The user doesn't have to know how much they need to support. If they don't,
carry on. With their agreement, write the shared limits where the next review
will find them: in the mechanism's body, or as a gap on it when today's use or
a declared plan goes past one.

The rubric is a guideline, not a gate. Each REQUIRED NOW finding is either in
"What changes are required" or, where closing it now isn't worth it, proposed
as a gap. Proposed gaps need the user's agreement. The security and privacy
baseline is never a gap.

"What we are intentionally NOT doing yet" is mandatory. Name the specific
hardening, abstraction, or operational work someone might expect, and say
which later level (if any) it belongs to.

If the review flagged existing over-engineering, list it separately. Removing
it is not part of the promotion unless the user agrees.

If the delta is large or contains decisions that are the user's to make, such
as choosing a monitoring stack or a public contract, ask before implementing.
If it adds or changes acceptance tests or rule docs, show the Gherkin and the
rule and get explicit approval for them, whatever the delta's size (see the
`forge-conventions-testing` skill). Which outcomes become gaps is the user's
call too. Otherwise, proceed.

## 4. Implement only the delta

- Make only the changes listed under "What changes are required."
- Don't redesign unrelated parts of the capability or fix unrelated issues.
- Don't implement what levels beyond the target expect.
- If you discover another required change, add it to the delta and say so.
- Delta items in disjoint files that don't depend on each other may run in
  parallel subagents, if your agent can run them. Anything touching shared
  files, migrations, or installs stays in the main session.

## 5. Verify

- Run the relevant tests, linters, and type checks. Fix failures your changes
  caused.
- Review as the choice says:
  - **`review both`**: run `forge-stability-review` again to verify the fixes,
    not to review from scratch. Give it the target level and the first review's
    findings you set out to fix. Resolve whatever it reports NOT RESOLVED, or
    explain why you can't.
  - **`review after`**: run `forge-stability-review` as step 2 describes, now
    on the finished work. Treat its findings as step 2's: fix each REQUIRED NOW
    finding or propose it as a gap, and remove what the delta added that it
    flags UNNECESSARY NOW. Anything it adds to the delta, say so.
  - **`review before`** or **`no review`**: no review. Check the delta
    yourself against the security and privacy baseline.

## 6. Record

Never record the new level while an outcome is unreviewed and the user hasn't
been told. At any effort, show what's still not reviewed and ask before
recording it. Being asked to promote doesn't answer that, and neither does an
earlier review whose report never said. With `no review`, nothing read the
code against the target: say so and ask before recording it.

Only when the last review passes for the target, or with `review before` or
`no review` once the checks pass: record the agreed gaps the kit's way, then
change the capability's `stability` last, and finish as the
`docqet-docs-maintain` skill's "Before you finish" describes. If it doesn't
pass, leave the level unchanged.

## 7. Report

Finish with the same format as step 3, reflecting what was actually done. Add
which reviews ran and their verdicts, the checks you ran with their results,
the Docqet section from `docqet diff`, and, if the promotion is incomplete,
what is still outstanding.
