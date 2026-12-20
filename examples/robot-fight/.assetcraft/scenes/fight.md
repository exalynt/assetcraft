---
assetcraft: scene
id: fight
name: Rooftop fight
description: >-
  One round in the rain. Both walk in and trade blows, the damage builds up, Volt backs off and shoots, and Wrecker falls apart.
size: [427, 240]
repeat: true
objects: # from back to front
  - {shows: object:arena#arena}
  - {shows: object:wrecker#stand, at: [350, 226], flip: true}
  - {shows: object:volt#stand, at: [75, 226]}
  - {id: rain, shows: object:arena#rain-near}
  - {id: rain-sound, shows: object:arena#rain-sound, volume: 0.25}
script:
  # They walk in.
  - volt: {play: walk, to: [185, 226], ms: 2000}
    wrecker: {play: walk, to: [245, 226], ms: 2000}
  - wait: 300
  # A punch: the first scratches.
  - volt: {play: light}
    wrecker: {play: hurt, after: volt.hit, wears: {damage: 1}}
    add:
      - {shows: object:combat#light-hit, at: [224, 178], after: volt.hit}
      - {shows: object:volt#light-sound, volume: 0.6}
      - {shows: object:wrecker#hurt-sound, after: volt.hit, volume: 0.5}
  # Wrecker slams the ground, and Volt is thrown back.
  - wrecker: {play: heavy}
    volt: {play: hurt, after: wrecker.hit, to: [160, 226], wears: {damage: 1}}
    add:
      - {shows: object:wrecker#slam, at: [194, 226], after: wrecker.hit}
      - {shows: object:wrecker#heavy-sound, volume: 0.7}
      - {shows: object:volt#hurt-sound, after: wrecker.hit, volume: 0.5}
  # Volt closes in again and kicks. From here on, Wrecker's chest sparks and smokes.
  - volt:
      - {play: walk, to: [195, 226], ms: 600}
      - {play: heavy}
    wrecker: {play: hurt, after: volt.hit, to: [262, 226], wears: {damage: 3}}
    add:
      - {shows: object:combat#heavy-hit, at: [232, 172], after: volt.hit}
      - {shows: object:volt#heavy-sound, after: 600, volume: 0.6}
      - {shows: object:combat#smoke, follows: wrecker.wound, after: volt.hit, ms: 9000}
      - {shows: object:combat#sparks, follows: wrecker.wound, after: volt.hit, ms: 9000}
  # He turns around, gets some distance, and turns back.
  - volt:
      - {play: run, flip: true, to: [90, 226], ms: 1100}
      - {flip: false}
  # One shot, and it's over.
  - volt: {play: shoot}
    add:
      - {shows: object:volt#muzzle, follows: volt.barrel, after: volt.fire}
      - {shows: object:volt#shot, at: [125, 178], to: [245, 178], ms: 450, after: volt.fire}
      - {shows: object:volt#shoot-sound, volume: 0.7}
      - {shows: object:wrecker#destroyed-sound, after: 698, volume: 0.9}
    wrecker: {play: destroyed, after: 698, stay: true}
  - wait: 1200
---

It shows what both robots have: each attack with its hit, the stages of damage, the spots that effects follow, and the end.
