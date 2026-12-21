---
assetcraft: object
id: volt
name: Volt
description: The good robot, a quick and fearless champion.
groups: [group:fighters]
look: >-
  A heroic cobalt blue armored robot with silver trim, a knight-like helmet with a low crest and a bright yellow visor, dark gray mechanical joints, a silver pistol in its front hand, a blue armored back hand and heavy armored boots
sound: >-
  Clean servos, tight metal and bright electric snaps.
assets:
  - id: volt
    type: sprite
    status: accepted
    description: >-
      64 tall, standing in a fighting stance, facing right, arms away from the body and legs apart.
  - id: stand
    type: animation
    status: accepted
    description: >-
      128x128. A loop. Calm and ready, its chest rising a little, its pistol steady.
  - id: walk
    type: animation
    status: accepted
    cues: {step: 10, other-step: 17}
    description: >-
      128x128. A loop, in place. A confident, springy walk with its pistol held out.
  - id: run
    type: animation
    status: accepted
    cues: {step: 7, step-2: 10, step-3: 14, step-4: 17}
    description: >-
      128x128. A loop, in place. A sprint leaning far forward, arms pumping.
  - id: crouch
    type: animation
    status: accepted
    description: >-
      128x128. It drops into a low guard and stays there.
  - id: jump
    type: animation
    status: accepted
    cues: {land: 16}
    description: >-
      128x128. It crouches, springs straight up, tucks its legs, and lands with bent knees.
  - id: light
    type: animation
    status: accepted
    cues: {hit: 9}
    description: >-
      128x128. One fast, straight punch to the right with its back fist, and back.
  - id: heavy
    type: animation
    status: accepted
    cues: {hit: 8}
    description: >-
      128x128. It winds up, then swings its back leg into one powerful high kick to the right, and sets it down again.
  - id: shoot
    type: animation
    status: accepted
    cues: {fire: 4}
    description: >-
      128x128. It braces, levels its pistol to the right, recoils once, and lowers it. No flash or shot drawn.
  - id: hurt
    type: animation
    status: accepted
    description: >-
      128x128. Its head and chest snap back to the left, and it recovers its guard.
  - id: muzzle
    type: effect
    status: accepted
    description: >-
      A short blue and white flash at the pistol.
    with: object:volt#shoot
  - id: shot
    type: effect
    status: accepted
    description: >-
      A blue ball of plasma that flies right.
    with: object:volt#shoot
  - id: damage
    type: animation
    status: accepted
    description: >-
      An overlay in 3 stages on every move: scratches and soot, then dents and cracks, then torn plating with painted wiring.
  - id: barrel
    type: animation
    status: accepted
    description: >-
      No art: where the end of its pistol is in each frame, for the muzzle flash.
  - id: destroyed
    type: animation
    status: accepted
    description: >-
      A scene of 3 to 4 s. Four or five small blasts run across the body, the limbs and the head blow off one by one, the core explodes, and the pieces bounce with sparks and then disintegrate.
  - id: light-sound
    type: sfx
    status: accepted
    description: >-
      A quick servo zip and a tight metal smack.
    with: object:volt#light
  - id: heavy-sound
    type: sfx
    status: accepted
    description: >-
      A rising servo whine, then a heavy, ringing metal hit.
    with: object:volt#heavy
  - id: shoot-sound
    type: sfx
    status: accepted
    description: >-
      A short electric charge, then a bright plasma zap.
    with: object:volt#shoot
  - id: step-sound
    type: sfx
    status: accepted
    description: >-
      One light metal footstep with a small servo click.
    with: object:volt#walk
  - id: hurt-sound
    type: sfx
    status: accepted
    description: >-
      A sharp metal clank with an electric crackle.
    with: object:volt#hurt
  - id: destroyed-sound
    type: sfx
    status: accepted
    description: >-
      Several small electric pops, then one big explosion and metal parts clattering down.
    with: object:volt#destroyed
states:
  - id: standing
    pieces:
      - {shows: object:volt#stand}
  - id: walking
    description: A footstep each time a foot comes down.
    pieces:
      - {shows: object:volt#walk}
      - {shows: object:volt#step-sound, after: walk.step, volume: 0.5}
      - {shows: object:volt#step-sound, after: walk.other-step, volume: 0.5}
  - id: running
    description: A footstep each time a foot comes down.
    pieces:
      - {shows: object:volt#run}
      - {shows: object:volt#step-sound, after: run.step, volume: 0.5}
      - {shows: object:volt#step-sound, after: run.step-2, volume: 0.5}
      - {shows: object:volt#step-sound, after: run.step-3, volume: 0.5}
      - {shows: object:volt#step-sound, after: run.step-4, volume: 0.5}
  - id: crouching
    pieces:
      - {shows: object:volt#crouch}
  - id: jumping
    description: Dust rolls out where it lands.
    pieces:
      - {shows: object:volt#jump}
      - {shows: object:combat#landing, at: [60, 120], after: jump.land}
  - id: light-attack
    description: A punch that lands, with its spark and its sound.
    pieces:
      - {shows: object:volt#light}
      - {shows: object:volt#light-sound, volume: 0.6}
      - {shows: object:combat#light-hit, at: [96, 93], after: light.hit}
  - id: heavy-attack
    description: A high kick that lands, with its starburst and its sound.
    pieces:
      - {shows: object:volt#heavy}
      - {shows: object:volt#heavy-sound, volume: 0.6}
      - {shows: object:combat#heavy-hit, at: [99, 91], after: heavy.hit}
  - id: shooting
    description: It fires its pistol, with the flash and the sound. How far the shot flies is up to the scene.
    pieces:
      - {shows: object:volt#shoot}
      - {shows: object:volt#shoot-sound, volume: 0.7}
      - {shows: object:volt#muzzle, follows: barrel, after: shoot.fire}
  - id: getting-hurt
    pieces:
      - {shows: object:volt#hurt}
      - {shows: object:volt#hurt-sound, volume: 0.5}
  - id: breaking-apart
    pieces:
      - {shows: object:volt#destroyed}
      - {shows: object:volt#destroyed-sound, volume: 0.9}
---

