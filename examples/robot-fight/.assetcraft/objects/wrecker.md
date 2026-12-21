---
assetcraft: object
id: wrecker
name: Wrecker
description: The bad robot, a hunched scrapyard brute that breaks things for fun.
collections: [collection:fighters]
look: >-
  A hunched, bulky rust-red and dark gray scrapyard robot with one big round red eye, a small grille mouth, a small, blunt steel gripper on its front arm, a thick back arm with a big fist, two short pipes on its shoulder and heavy iron legs
sound: >-
  Loose plates, grinding gears and a diesel engine. It never says a word: it beeps, buzzes and growls.
never: Hands that change their size, long blades or claws. The gripper stays closed when it strikes.
assets:
  - id: wrecker
    type: sprite
    description: >-
      64 tall, standing in a fighting stance, facing right, arms away from the body and legs apart.
  - id: stand
    type: animation
    description: >-
      128x128. A loop. Slow, heavy breathing, its gripper opening and closing a little.
  - id: walk
    type: animation
    cues: {step: 11, other-step: 17}
    description: >-
      128x128. A loop, in place. Heavy stomps, its whole body swaying.
  - id: run
    type: animation
    cues: {step: 10, step-2: 14, step-3: 18, step-4: 22}
    description: >-
      128x128. A loop, in place. A lumbering charge with its front arm held out.
  - id: crouch
    type: animation
    description: >-
      128x128. It sinks down behind its front arm and stays there.
  - id: jump
    type: animation
    cues: {land: 15}
    description: >-
      128x128. It squats, heaves itself straight up, and crashes down on both feet.
  - id: light
    type: animation
    cues: {hit: 11}
    description: >-
      128x128. It winds up across its chest, throws one hard punch to the right, and pulls back.
  - id: heavy
    type: animation
    cues: {hit: 13}
    description: >-
      128x128. It heaves its front arm high overhead, holds it, then slams its fist down on the ground to the right with its whole body, and straightens up.
  - id: shoot
    type: animation
    cues: {fire: 5}
    description: >-
      128x128. It plants its feet, levels its front arm to the right, recoils once, and lowers it. The shot comes out of its hand, and no flash or shot is drawn.
  - id: charge
    type: animation
    cues: {hit: 6}
    description: >-
      128x128. It coils, then rams forward low to the ground with its shoulder in front, one leg far behind it. The game moves it forward.
  - id: knockdown
    type: animation
    cues: {land: 6}
    description: >-
      128x128. A heavy hit throws it over backwards, and it crashes down flat on its back. The game moves it back.
  - id: get-up
    type: animation
    description: >-
      128x128. It lies flat on its back, pushes itself up onto one knee, and stands up again.
  - id: hurt
    type: animation
    description: >-
      128x128. It lurches back to the left with its front arm flung up, then hunches forward again.
  - id: muzzle
    type: effect
    description: >-
      A ragged orange and red flash at its hand.
    with: object:wrecker#shoot
  - id: slam
    type: effect
    description: >-
      The floor cracks, with a shock ring, rocks and dust, where its fist lands.
    with: object:wrecker#heavy
  - id: shot
    type: effect
    description: >-
      A red bolt that flies right.
    with: object:wrecker#shoot
  - id: damage
    type: animation
    description: >-
      An overlay in 3 stages on every move: scratches and soot, then dents and cracks, then torn plating with painted wiring.
  - id: wound
    type: animation
    description: >-
      No art: where the tear in its chest is in each frame, for the sparks and smoke of the last stage of damage.
  - id: crown
    type: animation
    description: >-
      No art: where the top of its head is in each frame, for the rain that splatters on it.
  - id: shoulder
    type: animation
    description: >-
      No art: where its back shoulder is in each frame, for the rain that splatters on it.
  - id: forearm
    type: animation
    description: >-
      No art: where its front arm is in each frame, for the rain that splatters on it.
  - id: destroyed
    type: animation
    description: >-
      A scene of 3 to 4 s. Four or five small blasts run across the body, the limbs and the head blow off one by one, the core explodes, and the pieces bounce with sparks and then disintegrate.
  - id: light-sound
    type: sfx
    description: >-
      A rusty hinge squeak and a short, scraping metal clang.
    with: object:wrecker#light
  - id: heavy-sound
    type: sfx
    description: >-
      A huge iron slam at once, with cracking concrete and rattling scrap.
    with: object:wrecker#heavy
  - id: charge-sound
    type: sfx
    description: >-
      A massive, dull body slam of steel on steel, with crunching plates.
    with: object:wrecker#charge
  - id: shoot-sound
    type: sfx
    description: >-
      A heavy mechanical clunk, then a deep, gritty laser blast.
    with: object:wrecker#shoot
  - id: step-sound
    type: sfx
    description: >-
      One heavy iron stomp with a rattle of loose plates.
    with: object:wrecker#walk
  - id: hurt-sound
    type: sfx
    description: >-
      A dull, dented metal bang with a gear slipping.
    with: object:wrecker#hurt
  - id: destroyed-sound
    type: sfx
    description: >-
      A sputtering engine, several small explosions, then one huge blast and heavy scrap crashing down.
    with: object:wrecker#destroyed
  - id: beeps
    type: sfx
    description: >-
      Under 1 s. It talks in low, menacing beeps, and never in words.
  - id: growl
    type: sfx
    description: >-
      Under 2 s. A threat with no words in it, all machine: motors that rev like a snarl, grinding gears and a harsh buzz.
  - id: laugh
    type: sfx
    description: >-
      1.4 s. A slow, evil laugh of heavy, low buzzes.
  - id: pain
    type: sfx
    description: >-
      Under 1 s. A distorted electronic squeal that breaks up.
  - id: giving-out
    type: sfx
    description: >-
      1.2 s. Its beeps slow down and sink as its power runs out.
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
      - {shows: object:combat#light-hit, at: [98, 95], after: light.hit}
  - id: heavy-attack
    description: Its fist slams the ground, and the floor cracks with rocks and dust.
    pieces:
      - {shows: object:wrecker#heavy}
      - {shows: object:wrecker#heavy-sound, after: heavy.hit - 145, volume: 0.8}
      - {shows: object:wrecker#slam, at: [88, 120], after: heavy.hit}
  - id: ramming
    description: It rams with its shoulder, and hits like a truck. How far it goes is up to the scene.
    pieces:
      - {shows: object:wrecker#charge}
      - {shows: object:combat#whoosh, after: 60, volume: 0.5}
      - {shows: object:wrecker#charge-sound, after: charge.hit - 40, volume: 0.8}
      - {shows: object:combat#heavy-hit, at: [98, 112], after: charge.hit}
  - id: shooting
    description: It fires from its hand, with the flash and the sound. How far the shot flies is up to the scene.
    pieces:
      - {shows: object:wrecker#shoot}
      - {shows: object:wrecker#shoot-sound, after: shoot.fire - 130, volume: 0.7}
      - {shows: object:wrecker#muzzle, at: [103, 70], after: shoot.fire}
  - id: getting-hurt
    pieces:
      - {shows: object:wrecker#hurt}
      - {shows: object:wrecker#hurt-sound, volume: 0.5}
  - id: knocked-down
    description: The heaviest hits put it on its back, with a crash. It stays down until it gets up. How far it goes is up to the scene.
    pieces:
      - {shows: object:wrecker#knockdown}
      - {shows: object:wrecker#hurt-sound, volume: 0.5}
      - {shows: object:combat#fall-sound, after: knockdown.land, volume: 0.9}
      - {shows: object:combat#landing, at: [50, 120], after: knockdown.land}
  - id: getting-up
    pieces:
      - {shows: object:wrecker#get-up}
  - id: breaking-apart
    pieces:
      - {shows: object:wrecker#destroyed}
      - {shows: object:wrecker#destroyed-sound, volume: 0.9}
---

