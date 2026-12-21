---
assetcraft: object
id: volt
name: Volt
description: The good robot, a quick and fearless champion.
collections: [collection:fighters]
look: >-
  A heroic cobalt blue armored robot with silver trim, a knight-like helmet with a low crest and a bright yellow visor, dark gray mechanical joints, a silver pistol in its front hand, a blue armored back hand and heavy armored boots
sound: >-
  Clean servos, tight metal and bright electric snaps.
voice: Robot Fight Volt knight
assets:
  - id: volt
    type: sprite
    description: >-
      64 tall, standing in a fighting stance, facing right, arms away from the body and legs apart.
  - id: stand
    type: animation
    description: >-
      128x128. A loop. Calm and ready, its chest rising a little, its pistol steady.
  - id: walk
    type: animation
    cues: {step: 10, other-step: 17}
    description: >-
      128x128. A loop, in place. A confident, springy walk with its pistol held out.
  - id: run
    type: animation
    cues: {step: 10, other-step: 14}
    description: >-
      128x128. A loop, in place. A sprint leaning far forward, both arms pumping hard, the one with the pistol too.
  - id: crouch
    type: animation
    description: >-
      128x128. It drops into a low guard and stays there.
  - id: jump
    type: animation
    cues: {land: 16}
    description: >-
      128x128. It crouches, springs straight up, tucks its legs, and lands with bent knees.
  - id: light
    type: animation
    cues: {hit: 9}
    description: >-
      128x128. One fast, straight punch to the right with its back fist, and back.
  - id: heavy
    type: animation
    cues: {hit: 8}
    description: >-
      128x128. It winds up, then swings its back leg into one powerful high kick to the right, and sets it down again.
  - id: flying-kick
    type: animation
    cues: {hit: 3}
    description: >-
      128x128. It leaps, flies to the right with one leg stretched out straight and its body leaning back, and holds that. It ends in the air, and land goes on from there. The game moves it forward.
  - id: shoot
    type: animation
    cues: {fire: 4}
    description: >-
      128x128. It braces, levels its pistol to the right, recoils once, and lowers it. No flash or shot drawn.
  - id: knockback
    type: animation
    description: >-
      128x128. A hard hit takes it off both feet, and it flies backwards with its arms and legs flung out in front. It ends in the air, and land goes on from there. The game moves it back.
  - id: land
    type: animation
    description: >-
      128x128. It comes down on both feet in a deep crouch, and straightens up. It goes after anything that ends in the air.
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
      128x128. Its head and chest snap back to the left, and it recovers its guard.
  - id: muzzle
    type: effect
    description: >-
      A short blue and white flash at the pistol.
    with: object:volt#shoot
  - id: shot
    type: effect
    description: >-
      A blue ball of plasma that flies right.
    with: object:volt#shoot
  - id: damage
    type: animation
    description: >-
      An overlay in 3 stages on every move: scratches and soot, then dents and cracks, then torn plating with painted wiring.
  - id: barrel
    type: animation
    description: >-
      No art: where the end of its pistol is in each frame, for the muzzle flash.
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
      No art: where its gun arm is in each frame, for the rain that splatters on it.
  - id: destroyed
    type: animation
    description: >-
      A scene of 3 to 4 s. Four or five small blasts run across the body, the limbs and the head blow off one by one, the core explodes, and the pieces bounce with sparks and then disintegrate.
  - id: light-sound
    type: sfx
    description: >-
      A quick servo zip and a tight metal smack.
    with: object:volt#light
  - id: heavy-sound
    type: sfx
    description: >-
      A rising servo whine, then a heavy, ringing metal hit.
    with: object:volt#heavy
  - id: shoot-sound
    type: sfx
    description: >-
      A short electric charge, then a bright plasma zap.
    with: object:volt#shoot
  - id: step-sound
    type: sfx
    description: >-
      One light metal footstep with a small servo click.
    with: object:volt#walk
  - id: hurt-sound
    type: sfx
    description: >-
      A sharp metal clank with an electric crackle.
    with: object:volt#hurt
  - id: destroyed-sound
    type: sfx
    description: >-
      Several small electric pops, then one big explosion and metal parts clattering down.
    with: object:volt#destroyed
  - id: lets-go
    type: voice
    description: >-
      Let's do this!
  - id: too-slow
    type: voice
    description: >-
      Too slow! For when he gets out of the way.
  - id: trash
    type: voice
    description: >-
      Time to take out the trash! Before the last blow.
  - id: ouch
    type: voice
    description: >-
      Agh! When a heavy hit gets him.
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
      - {shows: object:volt#step-sound, after: run.other-step, volume: 0.5}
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
      - {shows: object:volt#heavy-sound, after: heavy.hit - 60, volume: 0.6}
      - {shows: object:combat#heavy-hit, at: [99, 91], after: heavy.hit}
  - id: flying-attack
    description: A kick out of the air that lands with all of its weight.
    pieces:
      - {shows: object:volt#flying-kick}
      - {shows: object:combat#whoosh, after: 60, volume: 0.5}
      - {shows: object:volt#heavy-sound, after: flying-kick.hit, volume: 0.7}
      - {shows: object:combat#heavy-hit, at: [102, 77], after: flying-kick.hit + 60}
  - id: shooting
    description: It fires its pistol, with the flash and the sound. How far the shot flies is up to the scene.
    pieces:
      - {shows: object:volt#shoot}
      - {shows: object:volt#shoot-sound, volume: 0.7}
      - {shows: object:volt#muzzle, offset: [3, 1], follows: barrel, after: shoot.fire}
  - id: getting-hurt
    pieces:
      - {shows: object:volt#hurt}
      - {shows: object:volt#hurt-sound, volume: 0.5}
  - id: knocked-back
    description: A hard hit throws it back, and it lands on its feet. How far it goes is up to the scene.
    pieces:
      - {shows: object:volt#knockback}
      - {shows: object:volt#hurt-sound, volume: 0.5}
  - id: landing
    description: It comes down out of the air, and dust rolls out.
    pieces:
      - {shows: object:volt#land}
      - {shows: object:volt#step-sound, volume: 0.8}
      - {shows: object:combat#landing, at: [60, 120]}
  - id: knocked-down
    description: The heaviest hits put it on its back, with a crash. It stays down until it gets up. How far it goes is up to the scene.
    pieces:
      - {shows: object:volt#knockdown}
      - {shows: object:volt#hurt-sound, volume: 0.5}
      - {shows: object:combat#fall-sound, after: knockdown.land, volume: 0.6}
      - {shows: object:combat#landing, at: [50, 120], after: knockdown.land}
  - id: getting-up
    pieces:
      - {shows: object:volt#get-up}
  - id: breaking-apart
    pieces:
      - {shows: object:volt#destroyed}
      - {shows: object:volt#destroyed-sound, volume: 0.9}
---

