---
docqet: capability
id: play-scene
name: Play a scene
description: >-
  The game maker or the agent plays a scene or stops it at any moment, and can
  try other versions in it without changing what's written.
stability: alpha
within: feature:scenes
used-by: [persona:game-maker, persona:coding-agent]
follows:
  - rule:drafts-change-nothing-published
  - rule:unmade-asset-is-no-mistake
uses: [concept:scene, concept:draft]
---

It shows the newest drafts. The game maker hears it too, and can drag things to
where they should start, which is kept. The agent gets a moving picture without
sound, also of only what's published.
