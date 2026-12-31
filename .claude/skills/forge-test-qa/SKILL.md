---
name: forge-test-qa
description: QA a capability end to end against its business rules and stability level, verifying primarily through its acceptance tests and exploring by hand what they don't cover, report the issues found, clarify ambiguous rules and assumptions, then confirm which issues to fix and which business rules to record as acceptance tests before doing either.
disable-model-invocation: true
---

# QA a Capability

The user's request is the input. It names the capability, and may name an
effort and a focus, for example "QA conversations", "QA conversations, low
effort", or "QA conversations at high effort, focusing on reconnecting by
email". The effort is `low`, `medium`, or `high`, and sets how much time and
cost the run spends (see "Effort"). Without one, use `medium`. If no
capability is given, ask. A feature, a group of capabilities, can be named
too: QA each of its capabilities, sharing the setup.

Effort is most of the cost, since every page read stays in context for the
rest of the run. Below high, take a full snapshot of a page once, then use
`browser_find` or a targeted snapshot, as "Effort" says.

QA checks that the capability does what it's supposed to, through the paths
people actually take. It judges behavior. Read code to understand or explain
behavior, not to review it.

Where the business rules come from depends on where the repository keeps its
intention (forge's `AGENTS.md`, "Where intention lives"):

- **With Docqet**, the rules are the capability's Docqet rule docs, from
  `docqet show capability:<id>` and `docqet show` on each rule. Its acceptance
  tests verify them, each `Rule:` with a `docqet:verifies` annotation. Rules QA
  clarifies, gaps it finds, and open questions are recorded the
  `docqet-docs-maintain` skill's way, with the user's approval.
- **Without Docqet**, the rules come from the user, the acceptance tests, the
  project's docs, and the code. The acceptance tests are the specification.
  QA produces its report, writes only the acceptance tests and fixes the user
  approves, and records nothing else.

Either way, the acceptance tests are QA's primary form of verification. QA runs
them rather than repeating by hand what they cover, uses their scenarios to
know the rules and what to click through, and explores by hand the happy path
and what they leave out. Rules QA clarifies or finds uncovered get acceptance
tests, with the user's approval (see the `forge-conventions-testing` skill).

A library has no acceptance tests unless the user asked for them (see the
`forge-conventions-testing` skill's "Libraries"). There, run its end-to-end
tests in their place, take its rules from its docs and tests, and walk its
public API by hand the way a consumer would. Record rules QA settles in the
end-to-end tests for a core flow and in unit or integration tests for an edge
case, as far as the level expects them.

There are two phases. Steps 1–5 find and report issues, propose acceptance
tests, and change nothing in the project. Steps 6–7 fix only the issues the
user confirms and write only the acceptance tests, and with Docqet the
records, the user approves.

## 1. Understand the capability

- Find its stability level, as forge's `AGENTS.md` "Where intention lives"
  says. With Docqet, read the capability with `docqet show capability:<id>`:
  its description, personas, rules, gaps, tradeoffs, and open decisions, and
  note any mock or stub a gap or tradeoff explicitly allows. Read the rules
  and concepts it links to. Run `docqet touches` on its code to find what else
  relies on the same parts, and read the components and mechanisms it names,
  with their gaps and tradeoffs, so a known technical gap or a deliberate
  tradeoff isn't reported as a bug. Without Docqet, use the level the user
  gave, if any.
- Find where it lives: pages, routes, endpoints, services, tables, jobs,
  external integrations, and the tests that cover it.
- Find its acceptance tests: the `.feature` files for it, the level each
  scenario runs at, and the command that runs them, from the language or stack
  skill's testing reference or the project's CI. With Docqet, `docqet show` on each rule lists
  the tests that verify it. Read the scenarios. They state the rules, and
  their steps show the flows to click through and the data to set up.
- Find what it's supposed to do. Sources, most authoritative first: the user
  in this conversation, the capability's Docqet rule docs when there are any,
  its acceptance tests, the project's docs, specs or issues the project links
  to, other existing tests, then the code. Code shows what
  the capability does, not what it should do. Don't treat current behavior as the
  rule just because it's implemented.
- Work out what end to end means here: the primary workflow from a user's
  first action to the result they want, across every layer it crosses (UI,
  API, storage, background jobs, external services). When the capability has a
  UI, end to end starts there: the user's path is through its screens, not
  its endpoints.

A `focus` narrows where the effort goes, not how much: the focus gets the
effort's full checks, and the rest of the capability gets the primary workflow
once.

For a capability spanning several layers or repositories, research them in
parallel subagents if your agent can run them, one per layer or source, each
reporting what it found and where. Otherwise research them in turn.

## 2. Write down the business rules

List the rules the capability should follow, each with its source:

```
R1. <rule> (stated | assumed; source: <user | Docqet rule:<id> | acceptance test | doc | test | code path>; acceptance test: <file › Rule | none>; core | edge case)
```

Cover who can do what, valid and invalid inputs, states and transitions,
limits, calculations, what the user sees and when, and what happens on failure.
A rule is **stated** when a source says so, and **assumed** when you inferred
it from the code or common sense. Note whether each rule has an acceptance
test, and whether it's a core rule or an edge case (see the
`forge-conventions-testing` skill), since that decides whether the level
expects one.

Then list the ambiguities: where sources disagree, where they're silent on a
case that matters, or where the code does something a reasonable person could
read either way. Phrase each as a question with the options you see, which one
the code does now, and which one you'd assume.

## 3. Clarify before testing

Show the rules, then ask about the ambiguities whose answer decides whether
something is a bug. Ask the user, grouping the questions into one round, with
your recommended option first. Don't ask what you can find out
from the code, the docs, or by trying it.

For ambiguities that don't block testing, or that the user would rather leave
for now, state your assumption, carry on, and list them in the report. Rules
the user answers become **confirmed**. An answer that contradicts a Docqet
rule or an acceptance test changes the rule, so it needs that rule and its
test updated (step 5), and it's not an issue in the code until then.

## 4. Plan and run the checks

Plan checks against the rules, cut to the effort and judged by the stability
level (the sections after this one). Start with the acceptance tests:

- **Run the acceptance suite** for the capability first. A rule whose acceptance
  tests pass is verified. Don't check it again by hand.
- A failing acceptance test is an issue in the code, rated like any other
  broken rule, unless the user has said the rule is what's wrong.
  Don't change the test.

Then check by hand what the suite doesn't. At high effort:

- **Primary workflow**: the happy path end to end, with realistic data,
  following the core rules' scenarios through the UI where there is one.
  Passing acceptance tests don't replace this walk: it's what shows the
  pieces work together for a user.
- **Rules**: each rule without an acceptance test exercised at least once.
- **Edge cases**: those the acceptance tests don't cover, checked explicitly,
  not just when they come up (below).
- **Real data**: nothing mocked or stubbed without an explicit exception
  (below).
- **Access**: each role, signed out, and another tenant's data.
- **Presentation**, for UI: light and dark, on a phone (below), keyboard, and
  whatever the project's rules ask for.

Run them against the real thing as far as the project allows: the test
suites, lint, type checks, and build; the UI; the API; the database. Follow the
project's instructions on what may be run. If it says not to start a dev
server, don't, and report what that left unverified.

### Edge cases

For each rule and each step of the workflow, list the edge cases that apply
and aren't already covered by an acceptance test, then check every one. Write
the list down before running it. It goes in the report. Work through:

- **Boundaries**: zero, one, the maximum, just under and just over each limit,
  negative numbers, the first and last item, the ends of a date range.
- **Input**: empty, whitespace only, missing, very long, special characters
  and emoji, non-Latin text, leading and trailing spaces, different case, the
  wrong type or format, pasted content, HTML or script in text fields.
- **Duplicates and conflicts**: creating the same thing twice, double clicks
  and double submits, two users or tabs editing the same item, acting on
  something that was just deleted or changed elsewhere.
- **State**: first use with no data, one item, many items (pagination, long
  lists), an item in every status the capability has, and transitions that
  shouldn't be allowed, such as skipping a step or acting after completion.
- **Time**: time zones, daylight saving changes, midnight and month and year
  ends, past and far-future dates, expiry exactly at the limit, a session
  timing out mid-flow.
- **Interruption and failure**: reloading, going back, or leaving and
  returning mid-flow; losing the network; a slow or failing dependency; a
  multi-step action failing partway; retrying after a failure.
- **Numbers and money**, where the capability has them: rounding, precision,
  currency, very large values, division by zero.

Skip categories that don't apply, and say so in one line. Dig deeper around
rules marked assumed and around the open questions, where the rules are
least certain.

### Real data, no mocks

The capability must run on its real data and integrations. Check that nothing in
its runtime path is mocked, stubbed, faked, or hard-coded:

- **In the code**: search the capability's non-test code for mocks, stubs,
  fakes, fixtures, sample or placeholder data; hard-coded users, IDs, or
  responses; functions that return a fixed value or resolve literal data;
  simulated delays; "not implemented" and TODO paths; and flags or environment
  switches that turn mocks on, such as mock service workers or dev-only
  branches. Check what the build actually ships, not just the defaults.
- **At runtime**: confirm the UI's network requests reach the real API.
  Create or change something through the UI and confirm it's stored and
  survives a reload. Change something in storage and confirm the UI shows it.
  Confirm external services are actually called, in their test or sandbox
  mode.

Test doubles inside tests are fine, and so is the test data QA sets up. This
check is about the capability's own code paths.

A mock or stub is allowed only when an exception names it explicitly: the
user says so in this conversation, or, with Docqet, a gap or tradeoff names
it: on the capability, or, for one people can't see, on a component or
mechanism it relies on. A Prototype's general allowance for fake data isn't
an exception by itself. List each allowed exception under Verified with its
source. Any other mock or stub is an issue: Major, or Critical when it makes
the primary workflow look like it works when it doesn't, such as a save that
stores nothing or a send that sends nothing.

### Through the UI

When the capability has a UI, run the primary workflow and the rules through it,
as a user would, with whichever browser tools are available. Use the API and
database to set up data and to confirm what the UI did, not instead of it. An
API that behaves correctly doesn't mean the screen does. In the UI, check:

- **What it shows**: values, labels, formatting, counts, dates and times, and
  that they match what's stored, including after a reload.
- **How it responds**: loading, empty, and error states; validation messages
  and where they appear; disabled and hidden actions; confirmation and success
  feedback.
- **Where it goes**: navigation, links, back and forward, deep links, and what
  a signed-out user or a user without access sees.
- **How it looks**: the presentation checks above, plus text that overflows,
  truncates, or overlaps.
- **On a phone**: run the primary workflow again at phone width (360px and
  375px), not just a glance at each screen. Check the page never scrolls
  sideways, nothing is cut off or overlapping, tables and grids still read,
  dialogs and menus fit, navigation is reachable, touch targets stay usable,
  and fixed headers, footers, and action bars don't cover content. Check
  desktop width too, and a tablet width when the layout changes there. The
  project's responsive conventions, such as the `forge-conventions-standards`
  skill's `responsive.md`, say what's expected; where they apply at every
  level, so does this check. Set each width with the browser's resize tool,
  desktop at 1280px or wider. The browser window is sized to fit the user's
  screen, so its own width isn't a test width.

A rule the UI enforces must also hold at the API. Hiding a button doesn't
control access, so call the API directly for each access rule. Capture a
screenshot as evidence for each UI issue, and note the width it was taken at.
Save it in the QA folder (below).

If no browser tool is available or the app can't be run, say so. Don't
report the UI as verified because the API passed. List it under "Not
verified".

### How much it loads

For a capability with a UI at Beta or GA, measure the primary workflow
at every effort. It's one person opening the page, not a load test. A
stability review works these out from the code, so real numbers help it when
there are some, but it doesn't wait for them:

- **First visit**, with an empty cache: how many requests, how many bytes, and
  how long until it can be used, on a normal connection and on a slowed one.
  It can be used once the first thing the person came to do can be clicked or
  read. Leave out time spent waiting for you to click past a notice.
- **Second visit**: the same, counting only what's fetched over the network,
  not from the cache.
- **During the workflow**: what more it fetches after that, in one line.
- **At high effort**, whether memory comes back after leaving, and whether the
  counts grow as content is added.

Measure a production build, since a dev server sends many more, larger files.
If you can only reach a dev server, say so with the numbers. Browser tools can
list the network requests, and the page's own resource timings give sizes. A
local server is far faster than a real one, so slow both runs down: unless the
project says otherwise, 20 Mbps with 40 ms for normal, and 1.6 Mbps with
150 ms for slowed. If you stub sign-in or block an outside service, say what
that leaves out. A page that stops working when an outside service is blocked
is worth reporting.

Always report the numbers, with what most of the size is. They're an issue when they'd get in the way of the
people the capability is for, where they use it. Below GA there's no target to
miss unless the project set one, so don't raise an issue only because a number
could be smaller. As a guide, waiting over a minute on the slowed connection
each visit is Major and only on the first is Minor, unless the people it's for
are often on slow connections. If something couldn't be measured, list it under "Not
verified".

### Under load

The level decides whether to test load, and against what. The effort decides
how much of it to run:

| Level     | Low                                         | Medium                                                                  | High                                                                       |
| --------- | ------------------------------------------- | ----------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| Prototype | None                                        | None                                                                    | None                                                                       |
| Alpha     | None                                        | None                                                                    | None                                                                       |
| Beta      | None                                        | The primary workflow, timed with a realistic amount of data             | Also its busiest requests, with a realistic number of people at once       |
| GA        | The primary workflow, timed with peak data  | Its busiest and most critical requests at expected peak, with headroom | Also raise the load until it slows or fails, to find roughly where and how |

- **Realistic** comes from today's use, a declared plan, or an agreed target.
  Without any, pick a modest amount, say it's assumed, and carry on. Don't make
  the user come up with one.
- **Test what the capability puts load on**: its API, queries, or jobs. Skip
  software that runs on one person's device, static files a host serves, and
  anything whose use is plainly far below what it handles. Say in a line why.
- **If a stability review named what breaks down first, start there.**
- **Only a local or test environment that nobody else is using**, with test
  data. Never production, and never a third-party service: stub it, and say so.
  Ask before loading a shared environment.
- **Keep it short and small.** Raise the load in steps, about a minute in all
  below high effort, and stop when errors climb or the computer it runs on is
  struggling. Use a tool the project already has, or a small script in the QA
  folder. Don't add a dependency or a permanent load suite. Remove the data you
  added when you're done.
- **Say what the numbers mean.** A laptop isn't the production server, so
  treat times as rough. What carries over is the shape: a query that scans the
  whole table, time that grows with the data, a pool that runs out, or a lock
  everyone waits on. Look for that cause, not just the time.

At Beta it's an issue when it would get in the way at realistic volumes. At
GA it's also an issue when it misses an agreed target. Without one, report the
numbers and ask what the target should be. Slowing down far beyond expected
use isn't an issue: report where, and move on.

Without Docqet, test load only when the user asks.

### Rules for this phase

- Don't change project files in this phase, except to git-ignore the QA
  folder.
- The QA folder is `.playwright-mcp/` at the project root. Everything you
  create goes there: screenshots, snapshots, console logs, throwaway scripts,
  test data, and scratch tests. A Playwright browser tool writes its own files
  there, and refuses paths outside the project or that folder, so a temp-dir
  path fails. Include the folder in every file name you pass, such as
  `.playwright-mcp/qa-<what>-375.png`. A bare name lands in the project root.
- Before creating anything, check that the folder is ignored with
  `git check-ignore -q .playwright-mcp/`. If it isn't, add `/.playwright-mcp/`
  to the root `.gitignore`, and say so in the report. When you're done,
  `git status` should show nothing new besides that line. Move anything else
  you created into the folder, or delete it.
- Use local or test environments and test data. Never touch production or
  real customer data, and never send real emails, messages, or payments. Ask
  before anything destructive or outward-facing in a shared environment.
- When you start a dev server, use a port that's neither the framework's
  default (Vite's 5173) nor one the project sets anywhere: in its config, dev
  scripts, `.env` files, or Compose files, including the ports of other apps
  it runs beside. The user's own instances run there. Pick a free port outside
  all of them, pass it explicitly
  (`npm run dev -- --port <port> --strictPort`), point the browser at it, and
  stop the server when you're done.
- Reproduce each issue before reporting it, and narrow it to the fewest steps
  that show it.
- When you find an issue, keep going. One bug doesn't mean the rest works.
- If your agent can run subagents, run checks that share nothing in parallel
  subagents, such as tracing each rule through the code or test suites with
  their own data. Checks that share a browser, a database's data, or test data
  run one at a time in the main session.
- Use one browser by default, in the main session. Where each session starts
  its own browsers, as with forge's Playwright setup, another session can't
  touch yours through its browser tools, and you can't touch its.
- Keep browser output small, since a long page's snapshot runs to tens of
  thousands of characters. With Playwright MCP, take a full `browser_snapshot`
  on each new page and reuse its refs until the page changes. A ref that's gone
  returns an error saying to take a new one. To find or check something on a
  page you've already seen, use `browser_find`, or `browser_snapshot` with a
  `target`. At high effort, take a full snapshot whenever it helps. "Effort"
  says when at medium and low. Below high, once you've seen that a page is long,
  such as a list with many rows, don't take another full snapshot of it.
- Use as few model calls as you can, since each one re-reads the whole
  conversation. Fill a whole form with `browser_fill_form`, and send actions
  together when you don't need to see the result of one before the next.
- Close a browser with `browser_close`. Never kill Chrome or Playwright
  processes by name, such as with `pkill chrome`, even if a browser seems stuck.
  That takes down other sessions' browsers too. Report a browser you can't
  recover, and let the user decide.
- Use the extra browsers, where your agent has more than one, only when a
  check needs several sign-ins open at once, such as two roles on the same
  item, or trying one tenant's data while signed in as another.
- At high effort, browser checks can also run in parallel subagents, when each
  has its own browser and test data, such as its own tenant. Subagents share
  this session's browsers, so two on one browser land on the same page and
  sign-in and overwrite each other's work. Name the browser in the prompt, and
  tell it to use only that one. Browsers separate pages and sign-ins, not data.
  Every agent and session still uses the same app and database, so checks on
  the same data run one at a time. Without subagents or extra browsers, run
  browser checks one at a time in the main session.

## Scale to the stability level

With Docqet, judge against what the capability's level expects, from
`docqet rubric --level <level>`:

- **Prototype**: does it answer the question it's exploring, from its
  description and open decisions? Rough edges outside that question aren't
  issues.
- **Alpha**: the primary workflow must work for real. An edge case that breaks
  it, or loses or corrupts data, is an issue. Other edge-case polish can wait.
- **Beta** and **GA**: the full set of checks, including breaking changes.

Edge cases are checked at every level. The level decides which failures count
as issues, not whether to look; the effort decides how many are looked at.
Mocks and stubs need an explicit exception at every level.

Something only a later level expects isn't an issue. Neither is anything a
gap, tradeoff, or decision already declares, on the capability or on the
components and mechanisms it relies on. List it under
"Not issues at <level>" only when someone could reasonably expect it.

Without Docqet, there's no rubric to judge against, so scale by effort only:
a rule that's broken is an issue, and the user decides in step 6 what's worth
fixing.

Tenant isolation and leaked secrets are checked at every level, and a problem
there is always Critical.

## Effort

Effort controls how much of the capability a run checks, and so its time and
token cost. It's independent of the stability level. The level, where there's
one to judge by, sets the bar each check is judged by. Effort decides how many
checks run. A low-effort run on a GA capability judges what it checks by GA's bar, but it doesn't check
everything GA expects, so it can't say the capability meets GA.

The steps in this skill describe **high**. **Medium** and **low** do less:

| Part                       | Low                                                                                   | Medium                                                                                                                                     |
| -------------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Understand (1)             | The capability's Docqet docs, if any, and the primary workflow's path through the code. | Every layer the capability crosses.                                                                                                           |
| Rules and questions (2, 3) | The rules the primary workflow touches. Ask only what blocks running it.              | All the rules. Ask what decides whether something is a bug.                                                                                |
| Workflows                  | The primary workflow, once.                                                           | The primary workflow and at most two important secondary ones.                                                                             |
| Rules exercised by hand    | Those the primary workflow hits that no acceptance test covers.                       | Each rule without an acceptance test, once.                                                                                                |
| Edge cases by hand         | Those the primary workflow runs into. No separate list.                               | Boundaries, input, and state for core rules no acceptance test covers, and any case around an assumed rule or an open question.            |
| Acceptance tests proposed  | For rules clarified or changed in this run.                                           | Also for every rule the level expects one for that has none.                                                                               |
| Real data                  | Search the primary workflow's path for mocks, and confirm its save survives a reload. | Search the capability's code, and run the runtime checks on the primary workflow.                                                             |
| Load (Beta and GA only)    | See "Under load".                                                                     | See "Under load".                                                                                                                          |
| Presentation               | Desktop and 375px, light mode, on the primary workflow's screens.                     | Walk the primary workflow at desktop and 375px. Just look at its key screens at 360px and in dark mode.                                    |
| Subagents                  | None.                                                                                 | Only for separate repositories, or test suites that run long.                                                                              |
| Page reads                 | A full snapshot on each new page. Otherwise `browser_find` or a targeted snapshot.    | Also a full snapshot after an action that changes much of the page.                                                                        |
| Re-verify (7)              | Each fixed issue's steps only, then acceptance tests and project's checks once.       | As described in step 7.                                                                                                                    |

At every effort:

- Run the capability's acceptance tests.
- Run the primary workflow end to end, through the UI where there is one.
- Check tenant isolation: try the primary workflow's data from another tenant,
  at the API. The security and privacy baseline isn't a matter of effort.
- Run the project's checks: tests, lint, type checks, and build.
- At Beta and GA, measure what the primary workflow loads, where there's a UI.
- Reproduce each issue, with a screenshot for each UI issue, and report
  anything you run into outside the plan.

Report what the run skipped that the level expects, or without Docqet what
the high-effort run would have covered, under "Not verified", as skipped at
this effort, so the report never reads as more than it checked.

## 5. Report

```
Capability: <id>
Stability: <level> (source: <Docqet | user | none given>)
Effort: <low | medium | high>
Scope: <what was QA'd, environment, commit; through UI | API | code only>

Business rules
R1. <rule> (stated | assumed | confirmed; source; acceptance test: <file › Rule | none>)

Acceptance tests
- Ran: <command>: <passed / failed counts>
- Failing: <scenario>: Rule R<n>, listed as issue <n>

Issues
1. [<severity>] <title>
   Rule: R<n>
   Expected: ...
   Actual: ...
   Steps: 1. ... 2. ... (as a user's actions in the UI, where there is one)
   Evidence: <output, screenshot path, file:line of the cause if known>
   Suggested fix: <one line, sized to the level>

Open questions
Q1. <ambiguity>. Options: A (current behavior), B. Assumed: A.

Proposed acceptance tests
A1. <add | update | remove> R<n>, <file>: <why: clarified | changed | uncovered>
    <the Gherkin: the Rule and its Examples, or the diff to an existing one>

Proposed for Docqet (only with Docqet)
D1. <rule written or changed | gap | open decision>: <what, on which doc; a
    gap with its impact, likelihood, and reach>

Not issues at <level>
- <item>: the level it belongs to

Verified
- <check>: passed
- Edge cases: <each one checked that passed, grouped by rule or step>
- Real data: <what was confirmed real; each allowed mock or stub and its
  exception's source>
- Under load (Beta and GA, by effort): <what, data and people at once, realistic |
  assumed>; <times, errors>; <where it slows, and why>; <environment>
- Page size (Beta and GA, with a UI): first visit <requests, bytes, time normal /
  slowed>; second visit <the same>; <production build | dev server>

Not verified
- <check>: why (couldn't run, no access, out of scope, skipped at <effort>
  effort)
```

Severities:

- **Critical**: security or privacy, data loss or corruption, or the primary
  workflow is blocked.
- **Major**: a rule is broken or a common path fails, with no reasonable
  workaround.
- **Minor**: wrong, but there's a workaround or it's on an uncommon path.
- **Polish**: presentation, wording, consistency.

Propose acceptance tests for rules the user clarified or changed in this run,
and, with Docqet, for rules the capability's level expects one for that have
none (`docqet rubric`). Propose none where the level expects no automated
tests. Bug fixes, performance, and presentation issues don't get acceptance
tests of their own: fixing them restores behavior the rule already describes.
Write the Gherkin as the `forge-conventions-testing` skill describes, in the
domain's language, with Docqet each `Rule:` with its `docqet:verifies`
annotation.

With Docqet, also propose what to record in Docqet the kit's way: rules the
user clarified or stated, gaps QA found that won't be fixed now, and open
questions that don't block anything, as open decisions. Without Docqet, leave
that section out: nothing besides approved tests and fixes is written.

Order issues by severity. Omit empty sections. Keep things that work and
style preferences out of Issues. What passed belongs under Verified.

## 6. Confirm what to fix

Ask the user which issues to fix, grouping them by severity if there are
many, and recommending Critical and Major. Ask any open questions
whose answer changes an issue. An issue that hinges on an unanswered question
can't be fixed yet.

Ask separately which proposed acceptance tests to write, with the Gherkin in
front of the user. That answer is the explicit approval the
`forge-conventions-testing` skill requires, for those tests as shown, and with
Docqet for the rule docs they verify. One the user wants reworded gets shown
again before it's written.

With Docqet, ask which of the proposed Docqet records to write. Write only
what the user confirms.

For a mock or stub, the user can make an explicit exception instead of a fix.
With Docqet, offer to record it as a gap or tradeoff on the capability, so the
next QA run knows. Without Docqet, it's an exception for this run only.

If the user picks nothing, stop.

## 7. Fix, record the rules, and re-verify

- Write the approved acceptance tests, as shown, in the place the language
  or stack skill's testing reference names, with Docqet each `Rule:` with its
  `docqet:verifies` annotation. Each should pass once the confirmed fixes are in. One
  that still fails is a new issue: report it, and don't fix it without
  asking.
- With Docqet, write the confirmed Docqet records the `docqet-docs-maintain`
  skill's way.
- Fix only the confirmed issues, sized to the stability level. The level
  decides whether a fix may break things, as the standards, language and stack
  skills and, with Docqet, the `docqet-docs-maintain` skill's stability
  reference describe.
- If a fix needs a decision that's the user's to make, ask.
- Fixes may run in parallel subagents, if your agent can run them, only when
  they touch disjoint files. Re-verify in the main session once they're all
  in.
- Re-run each fixed issue's steps through the same path it was found on, in
  the UI and at the width where it showed, and the checks around it, to
  confirm the fix and catch regressions. Run the acceptance tests and the
  project's checks.
- Anything new found while fixing goes in the report. Don't fix it without
  asking.
- With Docqet, keep the docs the fixes affect current, as the
  `docqet-docs-maintain` skill says, such as removing a gap a fix closed, and
  finish as its "Before you finish" describes.
- Don't commit unless asked.

Report each confirmed issue as fixed (and how the fix was verified) or not
fixed (and why), each approved acceptance test as written and passing or
failing, then the checks you ran with their results, and any new issues
found.
