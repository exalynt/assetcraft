---
assetcraft: scene
id: volt-heavy
name: Volt heavy attack
description: >-
  Volt kicks high, with the starburst and the sound of a heavy hit.
size: [240, 160]
repeat: true
objects:
  - {shows: object:volt#stand, at: [76, 152]}
script:
  - volt: {play: heavy}
    add:
      - {shows: object:combat#heavy-hit, follows: volt, at: [99, 91], after: volt.hit}
      - {shows: object:volt#heavy-sound, volume: 0.6}
  - wait: 700
---
