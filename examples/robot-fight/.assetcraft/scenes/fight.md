---
assetcraft: scene
id: fight
name: Rooftop fight
description: >-
  One round in the storm, with its music, its announcer and its health bars. Both walk in and trade blows, the damage builds up, Volt backs off and shoots, and Wrecker falls apart.
size: [427, 240]
repeat: true
objects: # from back to front, each in its first state until the script says otherwise
  - {shows: object:arena}
  - {id: rain-behind, shows: object:arena#rain-far}
  - {shows: object:wrecker, at: [350, 226], flip: true}
  - {shows: object:volt, at: [75, 226]}
  - {id: rain, shows: object:arena#raining}
  - {id: song, shows: object:music#fight, volume: 0.35}
  - {id: volt-bar, shows: object:hud#full-health, at: [127, 30]}
  - {id: volt-face, shows: object:hud#volt-face, at: [29, 58]}
  - {id: wrecker-bar, shows: object:hud#full-health, at: [300, 30], flip: true}
  - {id: wrecker-face, shows: object:hud#wrecker-face, at: [398, 58], flip: true}
script:
  # They walk in, each with a shadow, and lightning strikes behind them.
  - volt: {play: walking, to: [185, 226], ms: 2000}
    wrecker: {play: walking, to: [252, 226], ms: 2000}
    add:
      - {shows: object:combat#shadow, follows: wrecker, at: [62, 118], behind: wrecker, ms: 12000}
      - {shows: object:combat#shadow, follows: volt, at: [62, 118], behind: wrecker, stay: true}
      - {shows: object:announcer#round-1, after: 300}
      - {shows: object:arena#lightning, behind: rain-behind, after: 900}
      - {shows: object:arena#thunder-near, after: 1000, volume: 0.4}
  - wait: 400
  # A punch: the first scratches.
  - volt: {play: light-attack}
    wrecker: {play: getting-hurt, after: volt.hit, wears: {damage: 1}}
    wrecker-bar: {play: most-health, after: volt.hit, ms: 100, stay: true}
  # Wrecker slams the ground, and Volt is thrown back.
  - wrecker: {play: heavy-attack}
    volt: {play: getting-hurt, after: wrecker.hit, to: [160, 226], wears: {damage: 1}}
    volt-bar: {play: most-health, after: wrecker.hit, ms: 100, stay: true}
  # Volt closes in again and kicks. From here on, Wrecker's chest sparks and smokes.
  - volt:
      - {play: walking, to: [200, 226], ms: 600}
      - {play: heavy-attack}
    wrecker: {play: getting-hurt, after: volt.hit, to: [270, 226], wears: {damage: 3}}
    wrecker-bar: {play: low-health, after: volt.hit, ms: 100, stay: true}
    add:
      - {shows: object:combat#smoke, follows: wrecker.wound, after: volt.hit, ms: 9000}
      - {shows: object:combat#sparks, follows: wrecker.wound, after: volt.hit, ms: 9000}
  # He turns around, gets some distance, and turns back.
  - volt:
      - {play: running, flip: true, to: [90, 226], ms: 1100}
      - {flip: false}
    add:
      - {shows: object:arena#lightning, behind: rain-behind, after: 500}
      - {shows: object:arena#thunder-far, after: 700, volume: 0.5}
  # One shot, and it's over.
  - volt: {play: shooting}
    add: {shows: object:volt#shot, at: [129, 164], to: [253, 164], ms: 450, after: volt.fire}
    wrecker: {play: breaking-apart, after: 698, stay: true}
    wrecker-bar: {play: no-health, after: 698, ms: 100, stay: true}
  - add: {shows: object:announcer#volt-wins, volume: 1}
  - wait: 1200
---

It shows what both robots have, and how it all comes together: each attack with its hit, the stages of damage, the spots that effects follow, the bars, the storm, and the end.
