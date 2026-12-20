---
assetcraft: scene
id: wrecker-light
name: Wrecker light attack
description: >-
  Wrecker swipes its claw, with the spark and the sound of a light hit.
size: [160, 144]
repeat: true
objects:
  - {shows: object:wrecker#stand, at: [58, 140]}
script:
  - wrecker: {play: light}
    add:
      - {shows: object:combat#light-hit, follows: wrecker, at: [112, 95], after: wrecker.hit}
      - {shows: object:wrecker#light-sound, volume: 0.6}
  - wait: 600
---
