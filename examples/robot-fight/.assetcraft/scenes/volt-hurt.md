---
assetcraft: scene
id: volt-hurt
name: Volt gets hurt
description: >-
  Volt takes a light hit to the chest, with its spark and its sound.
size: [160, 144]
repeat: true
objects:
  - {shows: object:volt#stand, at: [72, 140]}
script:
  - volt: {play: hurt}
    add:
      - {shows: object:combat#light-hit, follows: volt, at: [74, 95], flip: true}
      - {shows: object:volt#hurt-sound, volume: 0.5}
  - wait: 600
---
