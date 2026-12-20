---
assetcraft: scene
id: volt-shoot
name: Volt shoots
description: >-
  Volt fires its pistol, with the flash, the shot and the sound.
size: [240, 160]
repeat: true
objects:
  - {shows: object:volt#stand, at: [76, 152]}
script:
  - volt: {play: shoot}
    add:
      - {shows: object:volt#muzzle, follows: volt.barrel, after: volt.fire}
      - {shows: object:volt#shot, at: [115, 90], to: [290, 90], ms: 700, after: volt.fire}
      - {shows: object:volt#shoot-sound, volume: 0.7}
  - wait: 600
---
