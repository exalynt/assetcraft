---
assetcraft: scene
id: volt-light
name: Volt light attack
description: >-
  Volt punches, with the spark and the sound of a light hit.
size: [160, 144]
repeat: true
objects:
  - {shows: object:volt#stand, at: [58, 140]}
script:
  - volt: {play: light}
    add:
      - {shows: object:combat#light-hit, follows: volt, at: [96, 93], after: volt.hit}
      - {shows: object:volt#light-sound, volume: 0.6}
  - wait: 600
---
