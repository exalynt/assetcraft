---
assetcraft: object
id: wrecker
name: Wrecker
description: The bad robot, a hunched scrapyard brute that breaks things for fun.
groups: [group:fighters]
look: >-
  A hunched, bulky rust-red and dark gray scrapyard robot with one big round red eye, a small grille mouth, a three-pronged steel claw on its front arm, a thick back arm with a big fist, two short pipes on its shoulder and heavy iron legs
sound: >-
  Loose plates, grinding gears and a diesel engine.
assets:
  - id: wrecker
    type: sprite
    status: accepted
    description: >-
      64 tall, standing in a fighting stance, facing right, arms away from the body and legs apart.
  - id: stand
    type: animation
    status: accepted
    description: >-
      128x128. A loop. Slow, heavy breathing, its claw opening and closing a little.
  - id: walk
    type: animation
    status: accepted
    cues: {step: 11, other-step: 17}
    description: >-
      128x128. A loop, in place. Heavy stomps, its whole body swaying.
  - id: run
    type: animation
    status: accepted
    cues: {step: 10, step-2: 14, step-3: 18, step-4: 22}
    description: >-
      128x128. A loop, in place. A lumbering charge with its claw held out in front.
  - id: crouch
    type: animation
    status: accepted
    description: >-
      128x128. It sinks down behind its claw and stays there.
  - id: jump
    type: animation
    status: accepted
    cues: {land: 15}
    description: >-
      128x128. It squats, heaves itself straight up, and crashes down on both feet.
  - id: light
    type: animation
    status: accepted
    cues: {hit: 9}
    description: >-
      128x128. One short, quick swipe of its claw to the right, and back.
  - id: heavy
    type: animation
    status: accepted
    cues: {hit: 13}
    description: >-
      128x128. It heaves its claw high overhead, holds it, then slams it down on the ground to the right, and straightens up.
  - id: shoot
    type: animation
    status: accepted
    cues: {fire: 6}
    description: >-
      128x128. It plants its feet, levels its claw arm to the right, recoils once, and lowers it. The shot comes out of the claw, and no flash or shot is drawn.
  - id: hurt
    type: animation
    status: accepted
    description: >-
      128x128. It lurches back to the left with its claw flung up, then hunches forward again.
  - id: muzzle
    type: effect
    status: accepted
    description: >-
      A ragged orange and red flash at the claw.
    with: object:wrecker#shoot
  - id: slam
    type: effect
    status: accepted
    description: >-
      The floor cracks, with a shock ring, rocks and dust, where its claw lands.
    with: object:wrecker#heavy
  - id: shot
    type: effect
    status: accepted
    description: >-
      A red bolt that flies right.
    with: object:wrecker#shoot
  - id: damage
    type: animation
    status: accepted
    description: >-
      An overlay in 3 stages on every move: scratches and soot, then dents and cracks, then torn plating with painted wiring.
  - id: wound
    type: animation
    status: accepted
    description: >-
      No art: where the tear in its chest is in each frame, for the sparks and smoke of the last stage of damage.
  - id: destroyed
    type: animation
    status: accepted
    description: >-
      A scene of 3 to 4 s. Four or five small blasts run across the body, the limbs and the head blow off one by one, the core explodes, and the pieces bounce with sparks and then disintegrate.
  - id: light-sound
    type: sfx
    status: accepted
    description: >-
      A rusty hinge squeak and a short, scraping metal clang.
    with: object:wrecker#light
  - id: heavy-sound
    type: sfx
    status: accepted
    description: >-
      Grinding gears heave up, then a huge iron slam with rattling scrap.
    with: object:wrecker#heavy
  - id: shoot-sound
    type: sfx
    status: accepted
    description: >-
      A heavy mechanical clunk, then a deep, gritty laser blast.
    with: object:wrecker#shoot
  - id: step-sound
    type: sfx
    status: accepted
    description: >-
      One heavy iron stomp with a rattle of loose plates.
    with: object:wrecker#walk
  - id: hurt-sound
    type: sfx
    status: accepted
    description: >-
      A dull, dented metal bang with a gear slipping.
    with: object:wrecker#hurt
  - id: destroyed-sound
    type: sfx
    status: accepted
    description: >-
      A sputtering engine, several small explosions, then one huge blast and heavy scrap crashing down.
    with: object:wrecker#destroyed
states:
  - id: standing
    pieces:
      - {shows: object:wrecker#stand}
  - id: walking
    description: A footstep each time a foot comes down.
    pieces:
      - {shows: object:wrecker#walk}
      - {shows: object:wrecker#step-sound, after: walk.step, volume: 0.5}
      - {shows: object:wrecker#step-sound, after: walk.other-step, volume: 0.5}
  - id: running
    description: A footstep each time a foot comes down.
    pieces:
      - {shows: object:wrecker#run}
      - {shows: object:wrecker#step-sound, after: run.step, volume: 0.5}
      - {shows: object:wrecker#step-sound, after: run.step-2, volume: 0.5}
      - {shows: object:wrecker#step-sound, after: run.step-3, volume: 0.5}
      - {shows: object:wrecker#step-sound, after: run.step-4, volume: 0.5}
  - id: crouching
    pieces:
      - {shows: object:wrecker#crouch}
  - id: jumping
    description: Dust rolls out where it lands.
    pieces:
      - {shows: object:wrecker#jump}
      - {shows: object:combat#landing, at: [58, 120], after: jump.land}
  - id: light-attack
    description: A punch that lands, with its spark and its sound.
    pieces:
      - {shows: object:wrecker#light}
      - {shows: object:wrecker#light-sound, volume: 0.6}
      - {shows: object:combat#light-hit, at: [112, 95], after: light.hit}
  - id: heavy-attack
    description: Its claw slams the ground, and the floor cracks with rocks and dust.
    pieces:
      - {shows: object:wrecker#heavy}
      - {shows: object:wrecker#heavy-sound, volume: 0.7}
      - {shows: object:wrecker#slam, at: [108, 120], after: heavy.hit}
  - id: shooting
    description: It fires from its claw, with the flash and the sound. How far the shot flies is up to the scene.
    pieces:
      - {shows: object:wrecker#shoot}
      - {shows: object:wrecker#shoot-sound, volume: 0.7}
      - {shows: object:wrecker#muzzle, at: [110, 70], after: shoot.fire}
  - id: getting-hurt
    pieces:
      - {shows: object:wrecker#hurt}
      - {shows: object:wrecker#hurt-sound, volume: 0.5}
  - id: breaking-apart
    pieces:
      - {shows: object:wrecker#destroyed}
      - {shows: object:wrecker#destroyed-sound, volume: 0.9}
---

