---
assetcraft: scene
id: fight
name: Rooftop fight
description: >-
  One round in the storm, with its music, its announcer and its health bars. They storm at each other, trade blows, dodge and shoot, the damage builds up, and Wrecker falls apart. Both have something to say about it, Wrecker only in beeps. The rain splatters on both of them, until it stops halfway through.
size: [427, 240]
repeat: true
objects: # from back to front, each in its first state until the script says otherwise
  - {shows: object:arena}
  - {shows: object:wrecker, at: [470, 226], flip: true}
  - {shows: object:volt, at: [-40, 226]}
  - {id: song, shows: object:music#fight, volume: 0.35}
  - {id: volt-bar, shows: object:hud#full-health, at: [127, 30]}
  - {id: volt-face, shows: object:hud#volt-face, at: [29, 58]}
  - {id: wrecker-bar, shows: object:hud#full-health, at: [300, 30], flip: true}
  - {id: wrecker-face, shows: object:hud#wrecker-face, at: [398, 58], flip: true}
script:
  # Nobody ever moves on feet that stand still: they only get anywhere by running, leaping, flying or falling.
  # They come in from both sides, and at the announcer's word they storm at each other, each with a shadow and with the rain on it. It rains until step 5.
  - volt:
      - {play: running, to: [80, 226], ms: 550, after: 100}
      - {play: running, to: [168, 226], ms: 400, after: 1950}
    wrecker:
      - {play: running, to: [338, 226], ms: 600, after: 50}
      - {play: running, to: [250, 226], ms: 400, after: 1950}
    add:
      - {shows: object:hud#round-1-title, at: [213, 112], after: 150}
      - {shows: object:announcer#round-1, after: 250}
      - {shows: object:wrecker#growl, after: 550, volume: 0.9}
      - {shows: object:hud#fight-title, at: [213, 112], after: 2000}
      - {shows: object:announcer#fight, after: 2050}
      - {shows: object:volt#lets-go, after: 2550, volume: 0.8}
      - {shows: object:arena#rain-far, behind: wrecker, ms: 6722}
      - {shows: object:arena#rain-near, behind: volt-bar, ms: 6722}
      - {shows: object:arena#rain-sound, ms: 6722, volume: 0.25}
      - {shows: object:combat#shadow, follows: wrecker, at: [62, 118], behind: wrecker, ms: 12350}
      - {shows: object:combat#shadow, follows: volt, at: [62, 118], behind: wrecker, stay: true}
      - {shows: object:arena#splatter, follows: volt.crown, ms: 8050}
      - {shows: object:arena#splatter, follows: volt.shoulder, after: 350, ms: 7300}
      - {shows: object:arena#splatter, follows: volt.forearm, after: 700, ms: 6650}
      - {shows: object:arena#splatter, follows: wrecker.crown, after: 200, ms: 8050}
      - {shows: object:arena#splatter, follows: wrecker.shoulder, after: 550, ms: 7300}
      - {shows: object:arena#splatter, follows: wrecker.forearm, after: 850, ms: 6600}
  # Volt leaps, and his kick knocks Wrecker flat on his back.
  - volt:
      - {play: flying-attack, to: [230, 226], ms: 527}
      - {play: landing}
    wrecker:
      - {play: knocked-down, after: volt.hit + 60, to: [325, 226], ms: 434, wears: {damage: 1}}
      - {play: getting-up}
    wrecker-bar:
      - {play: most-health, after: volt.hit + 60, at: [300, 33], ms: 50, stay: true}
      - {play: most-health, at: [300, 30], ms: 50, stay: true}
    add:
      - {shows: object:hud#health-loss, follows: wrecker-bar, at: [106, 9], after: volt.hit + 60}
      - {shows: object:wrecker#pain, after: volt.hit + 100, volume: 0.9}
      - {shows: object:arena#lightning, behind: wrecker, after: volt.hit}
      - {shows: object:arena#thunder-near, after: volt.hit + 100, volume: 0.4}
  # Wrecker gets up, storms at him and rams him to the ground, and comes after him.
  - wrecker:
      - {play: running, to: [288, 226], ms: 190}
      - {play: ramming, to: [264, 226], ms: 620}
      - {play: running, to: [172, 226], ms: 480, after: 150}
    volt:
      - {play: knocked-down, after: 376, to: [130, 226], ms: 465, wears: {damage: 1}}
      - {play: getting-up}
    volt-bar:
      - {play: most-health, after: 376, at: [127, 33], ms: 50, stay: true}
      - {play: most-health, at: [127, 30], ms: 50, stay: true}
    add:
      - {shows: object:hud#health-loss, follows: volt-bar, at: [106, 9], after: 376}
      - {shows: object:wrecker#laugh, after: 700, ms: 1300, volume: 0.9}
  # He slams the ground, with the storm's last bolt behind him, but Volt leaps right over him.
  - wrecker: {play: heavy-attack}
    volt:
      - {play: crouching, ms: 150}
      - {play: jumping, to: [262, 226], ms: 558}
      - {play: landing}
    add:
      - {shows: object:volt#too-slow, after: 350, volume: 0.8}
      - {shows: object:arena#lightning, behind: wrecker, after: wrecker.hit}
      - {shows: object:arena#thunder-far, after: wrecker.hit + 200, volume: 0.5}
  # A punch from behind, and a kick that knocks him down again. Volt runs to get some distance.
  # Meanwhile the rain stops.
  - volt:
      - {play: running, flip: true, to: [236, 226], ms: 140}
      - {play: light-attack, ms: 400}
      - {play: heavy-attack, ms: 800}
      - {play: running, flip: false, to: [330, 226], ms: 460}
      - {flip: true}
    wrecker:
      - {play: getting-hurt, flip: false, after: 295, wears: {damage: 2}}
      - {play: knocked-down, to: [84, 226], ms: 434, wears: {damage: 3}}
      - {play: getting-up}
    wrecker-bar:
      - {play: some-health, after: 295, at: [300, 33], ms: 50, stay: true}
      - {play: some-health, at: [300, 30], ms: 50, stay: true}
      - {play: low-health, after: 455, at: [300, 33], ms: 50, stay: true}
      - {play: low-health, at: [300, 30], ms: 50, stay: true}
    add:
      - {shows: object:hud#health-loss, follows: wrecker-bar, at: [72, 9], after: 295}
      - {shows: object:hud#health-loss, follows: wrecker-bar, at: [38, 9], after: 850}
      - {shows: object:wrecker#pain, after: 880, volume: 0.9}
      - {shows: object:wrecker#beeps, after: 1650, volume: 0.9}
      - {shows: object:combat#smoke, follows: wrecker.wound, after: 850, stay: true}
      - {shows: object:arena#rain-far-ends, behind: wrecker}
      - {shows: object:arena#rain-near-ends, behind: volt-bar}
      - {shows: object:arena#rain-sound, ms: 600, volume: 0.1}
      - {shows: object:arena#rain-sound, ms: 1100, volume: 0.09}
      - {shows: object:arena#rain-sound, ms: 1600, volume: 0.06}
      - {shows: object:combat#sparks, follows: wrecker.wound, after: 850, stay: true}
  # Wrecker shoots, and Volt is thrown back, but lands on his feet.
  - wrecker: {play: shooting, ms: 700}
    volt:
      - {play: knocked-back, after: wrecker.fire + 350, to: [380, 226], ms: 527, wears: {damage: 2}}
      - {play: landing}
    volt-bar:
      - {play: some-health, after: wrecker.fire + 350, at: [127, 33], ms: 50, stay: true}
      - {play: some-health, at: [127, 30], ms: 50, stay: true}
    add:
      - {shows: object:wrecker#shot, at: [123, 168], to: [308, 168], ms: 350, after: wrecker.fire}
      - {shows: object:combat#light-hit, at: [312, 191], after: wrecker.fire + 350}
      - {shows: object:hud#health-loss, follows: volt-bar, at: [72, 9], after: wrecker.fire + 350}
      - {shows: object:volt#ouch, after: wrecker.fire + 380, volume: 0.8}
  # He charges in for the last blow, and runs right into Volt's shots. One after the other tears him apart.
  - wrecker:
      - {play: running, to: [200, 226], ms: 600}
      - {play: breaking-apart, stay: true}
    volt:
      - {play: shooting, after: 52, ms: 500}
      - {play: shooting, ms: 500}
      - {play: shooting, ms: 500}
      - {play: shooting, ms: 500}
      - {play: crouching, ms: 150, after: 800}
      - {play: jumping, to: [290, 226], ms: 558}
      - {play: landing}
    wrecker-bar:
      - {play: no-health, after: 600, at: [300, 33], ms: 50, stay: true}
      - {play: no-health, at: [300, 30], ms: 50, stay: true}
    add:
      - {shows: object:volt#shot, at: [341, 164], to: [227, 164], flip: true, ms: 300, after: 300}
      - {shows: object:combat#heavy-hit, at: [223, 191], after: 600}
      - {shows: object:hud#health-loss, follows: wrecker-bar, at: [6, 9], after: 600}
      - {shows: object:volt#shot, at: [341, 164], to: [227, 164], flip: true, ms: 300, after: 800}
      - {shows: object:combat#light-hit, at: [223, 187], after: 1100}
      - {shows: object:volt#shot, at: [341, 164], to: [227, 164], flip: true, ms: 300, after: 1300}
      - {shows: object:combat#light-hit, at: [221, 187], after: 1600}
      - {shows: object:volt#shot, at: [341, 164], to: [220, 164], flip: true, ms: 300, after: 1800}
      - {shows: object:combat#light-hit, at: [217, 187], after: 2100}
      - {shows: object:volt#trash, after: 100, volume: 0.8}
      - {shows: object:wrecker#giving-out, after: 1650, volume: 0.9}
      - {shows: object:hud#ko-title, at: [213, 112], after: 2550}
      - {shows: object:announcer#ko, after: 2650}
  - wait: 900
---

It shows what both robots have, and how it all comes together: every kind of attack with its hit, the stages of damage, the spots that effects follow, the bars, the storm, and the end.
