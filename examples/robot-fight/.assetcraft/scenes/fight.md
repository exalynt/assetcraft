---
assetcraft: scene
id: fight
name: Rooftop fight
description: >-
  One round in the rain. Both walk in and trade blows, the damage builds up, Volt backs off and shoots, and Wrecker falls apart.
size: [427, 240]
repeat: true
objects: # from back to front, each in its first state until the script says otherwise
  - {shows: object:arena}
  - {shows: object:wrecker, at: [350, 226], flip: true}
  - {shows: object:volt, at: [75, 226]}
  - {id: rain, shows: object:arena#raining}
script:
  # They walk in.
  - volt: {play: walking, to: [185, 226], ms: 2000}
    wrecker: {play: walking, to: [245, 226], ms: 2000}
  - wait: 300
  # A punch: the first scratches.
  - volt: {play: light-attack}
    wrecker: {play: getting-hurt, after: volt.hit, wears: {damage: 1}}
  # Wrecker slams the ground, and Volt is thrown back.
  - wrecker: {play: heavy-attack}
    volt: {play: getting-hurt, after: wrecker.hit, to: [160, 226], wears: {damage: 1}}
  # Volt closes in again and kicks. From here on, Wrecker's chest sparks and smokes.
  - volt:
      - {play: walking, to: [195, 226], ms: 600}
      - {play: heavy-attack}
    wrecker: {play: getting-hurt, after: volt.hit, to: [262, 226], wears: {damage: 3}}
    add:
      - {shows: object:combat#smoke, follows: wrecker.wound, after: volt.hit, ms: 9000}
      - {shows: object:combat#sparks, follows: wrecker.wound, after: volt.hit, ms: 9000}
  # He turns around, gets some distance, and turns back.
  - volt:
      - {play: running, flip: true, to: [90, 226], ms: 1100}
      - {flip: false}
  # One shot, and it's over.
  - volt: {play: shooting}
    add: {shows: object:volt#shot, at: [129, 164], to: [245, 164], ms: 450, after: volt.fire}
    wrecker: {play: breaking-apart, after: 698, stay: true}
  - wait: 1200
---

It shows what both robots have: each attack with its hit, the stages of damage, the spots that effects follow, and the end.
