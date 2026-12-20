---
assetcraft: scene
id: wrecker-hurt
name: Wrecker gets hurt
description: >-
  Wrecker takes a light hit to the chest, with its spark and its sound.
size: [160, 144]
repeat: true
objects:
  - {shows: object:wrecker#stand, at: [72, 140]}
script:
  - wrecker: {play: hurt}
    add:
      - {shows: object:combat#light-hit, follows: wrecker, at: [78, 97], flip: true}
      - {shows: object:wrecker#hurt-sound, volume: 0.5}
  - wait: 600
---
