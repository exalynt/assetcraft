---
docqet: capability
id: describe-assets-for-code
name: Tell the project's code how to play them
description: >-
  The agent has the project's code told where each published asset is, how it
  plays and how each state goes together, so that no number is copied by hand.
stability: alpha
within: feature:handoff
used-by: [persona:coding-agent]
follows:
  - rule:hand-changes-not-lost
  - rule:code-told-only-what-project-has
  - rule:state-given-whole
uses: [concept:published-asset, concept:project-copy, concept:manifest]
---

The manifest is kept up to date by itself, and storage can have one of its own.
The agent can also ask about one asset or one state. How loud a sound in a
state is said to be has the sound balance in it already.
