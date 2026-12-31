---
docqet: capability
id: put-together-state
name: Put a movement's effects and sounds together
description: >-
  The game maker or the agent joins an animation or a picture with the effects
  and sounds that go with it, from any object, as one state.
stability: alpha
within: feature:states
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:nothing-deleted-without-a-yes
  - rule:unmade-asset-is-no-mistake
  - rule:breaking-change-refused
  - rule:doc-change-keeps-the-rest
uses: [concept:state]
---

States can be copied, renamed, put in another order and deleted. An object's
first state is how it is when nothing else is said. What a deleted state was
made of stays.
