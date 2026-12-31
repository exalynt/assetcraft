---
docqet: capability
id: check-sound-timing
name: Check when a sound is heard
description: >-
  The agent learns when each sound of a state is first heard and when it's
  loudest, and how far that is from the hit.
stability: alpha
within: feature:close-looks
used-by: [persona:coding-agent]
uses: [concept:state, concept:cue]
---

Most sounds are loudest some time after they start, so one that starts on the
hit is heard late. The agent is told what would put it right, and nothing is
changed by itself: a sound that swells may be meant to be off.
