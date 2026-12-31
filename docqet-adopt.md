# Adopting Docqet

- Scope: the whole repository
- Started: 2026-12-31
- Reviewed at: 9244af7

Proposals made by an agent from the code, tests and docs. Nothing here is
declared until it's written as a Docqet doc. Edit freely: change an item's
state or wording, or answer a question under it.

## Map

Confirmed as the map to work from. Each area and feature is written once the capabilities in it are confirmed.

Areas:

1. confirmed: area:art, Art. Pictures, animations and effects, made or changed. From `README.md:68-77`, `docs/making.md:7-16`.
2. confirmed: area:sound, Sound. Sound effects, music and speech, made, changed and balanced. From `README.md:76`, `assetcraft/sound/__init__.py:1`.
3. confirmed: area:direction, Direction. What the art and sound should be, and what's still missing. From `docs/workflow.md:15-27`.
4. confirmed: area:review, Review. Seeing and hearing things together before settling on them. From `README.md:36-46`, `docs/canvas.md:3-10`.
5. confirmed: area:delivery, Delivery. Keeping what's chosen, and getting it to where the project loads it. From `docs/publishing.md:3`, `docs/in-your-game.md:3`.

Features, each with the problems below that it seems to solve:

6. confirmed: feature:pictures, Pictures, in Art. Characters, items and backgrounds as true pixel art, with recoloring and stages of damage. Solves 31, 32. From `README.md:72`, `assetcraft/cli/pictures.py:26-80`.
7. confirmed: feature:interface-art, Interface art, in Art. Buttons in all their states, and panels that stretch. Solves 32. From `assetcraft/cli/ui.py:1-8`.
8. confirmed: feature:animations, Animations, in Art. Movement from one sprite, retimed and touched up without making it again. Solves 33, 34. From `assetcraft/cli/animate.py:1-89`, `assetcraft/cli/parts.py:1-20`.
9. confirmed: feature:overlays, Overlays, in Art. Clothes, gear and marks that move with a character. From `assetcraft/cli/overlay.py:1-13`.
10. confirmed: feature:sequences, Sequences, in Art. Several things on one timeline, made into one animation. From `assetcraft/cli/sequence.py:1-5`.
11. confirmed: feature:visual-effects, Visual effects, in Art. Explosions, magic and weather, ready-made or the project's own. From `assetcraft/cli/effect.py:1-73`.
12. confirmed: feature:code-drawn-art, Code-drawn art, in Art. Art that the project's own code draws, kept with that code. From `assetcraft/cli/draw.py:1-14`.
13. confirmed: feature:sound-effects, Sound effects, in Sound. Noises from a description, and variations of one. From `assetcraft/cli/sounds.py:14-26`.
14. confirmed: feature:music, Music, in Sound. Pieces that loop without a gap. From `assetcraft/cli/sounds.py:29-38`.
15. confirmed: feature:voices, Voices, in Sound. Lines spoken in a saved voice. From `assetcraft/cli/voices.py:1-71`.
16. confirmed: feature:sound-editing, Sound editing, in Sound. Cutting, filtering and layering a finished sound. From `docs/making.md:154-229`.
17. confirmed: feature:sound-balance, Sound balance, in Sound. How loud each sound is beside the others. Solves 36. From `assetcraft/cli/balance.py:1-9`.
18. confirmed: feature:project-guide, Project guide, in Direction. The theme, look and rules that everything made has to fit. Solves 31. From `docs/workflow.md:15-27`.
19. confirmed: feature:asset-catalog, Asset catalog, in Direction. Every asset, whether it's published, and what's left to do. Solves 39. From `assetcraft/project/find.py:1`, `assetcraft/project/left.py:1-3`.
20. confirmed: feature:recommendations, Recommendations, in Direction. What a character or place could use, to pick from. Solves 37. From `docs/workflow.md:174-187`.
21. confirmed: feature:canvas, Canvas, in Review. Everything side by side at true size, on boards that can be linked to. Solves 30. From `docs/canvas.md:1-110`.
22. confirmed: feature:states, States, in Review. An animation, its effects and its sounds, lined up as one thing. Solves 35. From `docs/canvas.md:112-185`.
23. confirmed: feature:scenes, Scenes, in Review. A moment of the project played with several things in it. Solves 30. From `docs/canvas.md:187`.
24. confirmed: feature:close-looks, Close looks, in Review. One enlarged picture of how something moves or when it sounds, for an agent to check. Solves 40. From `docs/checking.md:1-96`.
25. confirmed: feature:publishing, Publishing, in Delivery. Choosing a version, clearing the others, and going on with it later. Solves 34, 38. From `docs/publishing.md:6-91`.
26. confirmed: feature:handoff, Handoff, in Delivery. The files, timings and states that the project's code loads. From `docs/in-your-game.md:12-103`.
27. confirmed: feature:asset-hosting, Asset hosting, in Delivery. Sending published files to storage of the user's own, and getting them back. From `docs/publishing.md`, `assetcraft/game/upload.py:1-9`.

Proposed to write nothing for, as areas or features:

- Installing for agents, and checking what's missing: a step before using it. Raised as question A5.
- Boards and links: capabilities of the canvas.
- Taking in art made elsewhere, versions and their names, and changing a published asset: capabilities of Publishing.
- Rigs and touching up: capabilities of Animations. Backdrops, damage and recoloring: capabilities of Pictures.

## 1. Personas and problems

Confirmed and written. The docs in `docqet/` have the wording, with nothing that only holds for games but the persona.

28. confirmed: persona:game-maker, "Theo" (invented). Makes a game with a coding agent, and judges the art and sound without making them by hand. Has a strong GPU. From `README.md:5,84,96-97`. Image: https://randomuser.me/api/portraits/men/75.jpg
29. confirmed: persona:coding-agent, "Pixel" (invented). A coding agent that makes, checks and publishes art and sound when asked. From `docs/checking.md:12`, `docs/in-your-game.md:3-4`. Image: https://api.dicebear.com/9.x/bottts/svg?seed=Pixel
30. confirmed: problem:art-clashes-in-place, "Good art wrong in place". A sprite that looks good alone looks wrong in my game: the hero disappears into the floor, or the music doesn't suit the place. Felt by 28. From `README.md:38-40`.
31. confirmed: problem:mismatched-set, "Art that doesn't match". Each piece looks fine, but the tenth enemy doesn't look like it belongs with the first. Felt by 28. Inferred from `README.md:45-46`.
32. confirmed: problem:generated-art-not-usable, "Generated art not game-ready". A picture from a model has blurry pixels, too many colors and an odd size, so I can't put it in a game as it is. Felt by 28. Inferred from `README.md:94-95`.
33. confirmed: problem:characters-change-shape, "Characters changing between poses". When a character is drawn again in another pose, its hand or its size comes out different. Felt by 28. From `docs/animation.md:99`, `docs/workflow.md:88`.
34. confirmed: problem:small-change-starts-over, "Small changes starting over". I want one thing different, now or months later, and all of it comes out different. Felt by 28. From `kit/assetcraft-pixel-generation/SKILL.md:73`, and inferred from `README.md:95`.
35. confirmed: problem:hits-out-of-step, "Hits out of step". The crash comes a moment late, or the sparks are beside the boot, so a hit feels weak. Felt by 28. From `docs/canvas.md:133`, `docs/checking.md:39`.
36. confirmed: problem:sounds-unevenly-loud, "Footsteps loud as explosions". Sounds from different places are nowhere near as loud as they should be beside each other. Felt by 28. From `docs/making.md:217-218,233`.
37. confirmed: problem:unsure-what-is-needed, "Unsure what's needed". I have a character, and don't know which movements, effects and sounds it should have. Felt by 28. From `README.md:79`.
38. confirmed: problem:tries-cost-money, "Every try costing money". Getting art right takes many tries, and each one uses up credits. Felt by 28. Inferred from `README.md:6,92`.
39. confirmed: problem:too-much-to-read, "Too many assets to read". A project has more art and sound than I can read through, so I miss what's there. Felt by 29. From commit afd2f8f.
40. confirmed: problem:cannot-watch-or-listen, "Can't watch or listen". I only see still pictures and hear nothing, so I can't tell whether a movement or a sound came out right. Felt by 29. From `docs/checking.md:12`, `docs/workflow.md:98`.

Left out, and why: too many small files to load, and a repository that grows too large (`docs/in-your-game.md:148`, `docs/publishing.md:157`). Both may be real, and wait for the deep pass on Delivery.

## 2. Publishing

Confirmed and written, with alpha for all five. The docs in `docqet/` have the wording. Two gaps came with it, from C2 and C3: gap:uncommitted-version-replaced-silently and gap:overlaid-asset-can-be-deleted.

From the deep pass on Publishing. Its area and feature are written with it.

Capabilities, each with alpha as its proposed level: the main ways through are tested and CI runs them, but how sources are kept has just changed in a way that breaks older projects (`docs/upgrading.md:3-15`), and nothing here shows how much it's used.

41. confirmed: capability:publish-asset, Publish the chosen version. The version that was picked becomes the one the project has, kept with what it was made from, and the other versions go. Several assets can be published at once when each has only one version. Used by 29. Follows 46 to 49. Its body: versions are named by a letter or a few words, so that both know which is meant, and one that would add more than 1 MB is only published once that's confirmed. From `assetcraft/game/publish.py:116`, `assetcraft/project/ready.py:66`.
42. confirmed: capability:change-published-asset, Change a published asset. A new version is made from what a published one was made from, months later or on another computer. Used by 29. Follows 45, 46, 50. From `docs/publishing.md:38-65`, `assetcraft/game/remake.py:190`.
43. confirmed: capability:discard-drafts, Throw drafts away. One version, an asset's drafts, or all of an object's go, and what's published stays. Used by 28 and 29. Follows 46, 47. From `assetcraft/game/clean.py:153,185`.
44. confirmed: capability:delete-asset, Delete an asset. It's taken out of the project, with its drafts and what it was made from. Used by 28 and 29. Follows 47, 49, 51. From `assetcraft/project/delete.py:247`.
52. confirmed: capability:add-outside-art, Take in art made elsewhere. A finished picture or sheet comes in exactly as it is, to be published like the rest. Used by 29. Follows none. From `assetcraft/pictures/add.py:52`, `kit/assetcraft-publish/SKILL.md:151-164`.

Rules, all product:

45. confirmed: rule:published-asset-can-be-remade, A published asset can be worked on from what the project shares. Published again unchanged, it's the same. Large originals are the exception, by choice: 55. From `CLAUDE.md`, under `game/`, and `tests/e2e/test_life_of_an_asset.py:86`.
46. confirmed: rule:drafts-change-nothing-published, A draft never changes what the project has. The published version stays until another is published. From `docs/publishing.md:40-41`, `tests/e2e/test_life_of_an_asset.py:76`.
47. confirmed: rule:nothing-deleted-without-a-yes, Nothing is deleted without a yes. It's said first what would go. Publishing a version is a yes for the other versions of that asset, and only those. From `CLAUDE.md`, under Rules, and `docs/publishing.md:176`.
48. confirmed: rule:several-versions-need-one-named, One of several versions is only published when it's named. Publishing many at once leaves those with several. From `docs/publishing.md:32`, `tests/integration/test_publish_and_clean.py:15,122`.
49. confirmed: rule:hand-changes-not-lost, A file changed by hand is never overwritten or deleted without asking, unless it can be had back. From `assetcraft/game/export.py:110-117`, `tests/integration/test_publish_and_clean.py:51,176`.
50. confirmed: rule:partial-change-keeps-the-rest, Changing part of a published picture leaves every other pixel as it was, those fixed by hand too. From `docs/publishing.md:61-62`, `tests/integration/test_remake.py:91,122,173`.
51. confirmed: rule:asset-in-use-not-deleted, An asset that's in use can't be deleted. In use means that a state, a scene, a sequence, a voice or another sound needs it. The project's own code isn't checked. From `docs/publishing.md:198-200`, `tests/integration/test_publish_and_clean.py:176`.

Concepts:

53. confirmed: concept:draft, Draft. One version of an asset that's being tried, only on the computer that made it. From `docs/format.md:419-432`.
54. confirmed: concept:published-asset, Published asset. The version that was settled on, kept with what it was made from. It isn't final, and it's only shared once it's committed and pushed. From `docs/publishing.md:38-41,95`.

Tradeoffs:

55. confirmed: tradeoff:large-originals-stay-local, Large originals aren't shared, on 42. Benefit: an asset adds a few KB to the project. Drawback: drawn again on another computer, one can come out slightly different. From `docs/publishing.md:67-69`.
56. confirmed: tradeoff:other-versions-go-at-once, Publishing clears the other versions, on 41. Benefit: one version is left, and nothing has to be tidied, which is a guess (C1). Drawback: one that was cleared by mistake can't be had back. From `assetcraft/cli/publish.py:15`.
57. confirmed: tradeoff:no-history-of-its-own, Older published versions aren't kept, on 41. Benefit: git has the only history. Drawback: one that was never committed is gone once it's replaced. From `docs/publishing.md:35-36`.

Left out, and why:

- Naming a version, as a capability: a step toward publishing, so it's in the body of 41.
- The 1 MB limit, as a rule: another number would do as well, so it's in the body of 41. No test covers it.
- Version, as a concept: it's in 53.
- A real person's voice never being shared unasked: waits for Voices.
- tries-cost-money, as solved by this: making things here is what costs nothing.

## 3. Asset hosting

Confirmed and written, all three as prototypes. The docs in `docqet/` have the wording.

The feature is 27 on the map. It rests on commit c013f6c.

58. confirmed: capability:host-published-assets, Send published assets to storage. The agent sends each published asset to storage of the user's own, where the finished project loads it from. Used by 29. Follows 62 to 64. Its body: the user gives the keys for it once on each computer. From `assetcraft/game/upload.py`, `docs/publishing.md`, `tests/integration/test_destinations.py:60`.
59. confirmed: capability:restore-published-files, Get published files back. Those that aren't on this computer come back from storage, or it's checked that all of them could. Used by 29. Follows 65. From `assetcraft/game/pull.py`, `tests/integration/test_destinations.py:82,102`.
60. confirmed: capability:pack-small-sounds, Join small sounds into packs. Hundreds of small sounds are loaded as a few files. Used by 29. Follows 62. From `assetcraft/game/upload.py`, under packs, `tests/integration/test_destinations.py:112`.

Level: prototype, since none has been used with a real bucket yet.

61. moved: delivering to several folders is for the batch on Handoff.

Rules, all product:

62. confirmed: rule:hosted-files-never-change, What's in storage is never overwritten or deleted. A project that's already released goes on loading what it was built with. From `assetcraft/game/upload.py:3-4`, `docs/publishing.md`. Settles B2.
63. confirmed: rule:storage-keys-never-in-the-project, Storage keys are never kept in the project, or shown. From `CLAUDE.md`, under Rules, `assetcraft/shared/keys.py:1`.
64. confirmed: rule:one-place-holds-up-no-other, A place that can't be reached holds up no other. The asset is published all the same, and goes to the rest. From `docs/publishing.md`, `tests/integration/test_destinations.py:71`.
65. confirmed: rule:restored-files-are-the-published-ones, A file that's brought back is the one that was published, and one that's here is never touched. From `assetcraft/game/pull.py`, `assetcraft/cli/pull.py`.

Gap, found in the code after the batch:

68. confirmed: gap:lost-pack-goes-unnoticed, A lost pack of sounds goes unnoticed, on 60. Checking storage and sending everything again both leave packs out. From `assetcraft/game/upload.py`, `to_pack`, and `assetcraft/game/pull.py`, `check`.

Problems, both felt by 28:

66. confirmed: problem:project-too-large-to-share, "Project too large to share". Every version of every picture and sound stays in the project's history, so it gets slow to copy. Solved by 58 and 59. From `docs/publishing.md:176`.
67. confirmed: problem:too-many-small-files, "Hundreds of files to load". My project has hundreds of small sounds, and each one is loaded by itself, so it starts slowly. Solved by 60. From `docs/in-your-game.md:148`, commit 75bb759.

## 4. Handoff

Confirmed and written, with alpha for both. The docs in `docqet/` have the wording. The feature is 26 on the map. From the deep pass at d6ada54.

Problem, felt by 28:

69. confirmed: problem:code-out-of-step-with-art, "Old numbers in the code". I make a picture or a sound again and its frames and times change, but my project's code still has the old numbers, so it plays wrong. Inferred from `docs/format.md:493`, `docs/in-your-game.md:50`.

The feature solves 69 and 35.

Capabilities, both used by 29, with alpha as their level: the main ways through are tested and CI runs them, but what the code is given still grows.

70. confirmed: capability:copy-published-assets, Copy published assets into the project. The agent puts each published asset where the project loads it from, and again each time a new version is published. Follows 47, 49, 64, 74. Its body: the place is said once for all, or for a group, an object or one asset, more folders can have copies, and each copy is the published file unchanged. Takes in 61. From `assetcraft/game/export.py`, `tests/integration/test_export.py`.
71. confirmed: capability:describe-assets-for-code, Tell the project's code how to play them. The agent has the project's code told where each published asset is, how it plays and how each state goes together, so that no number is copied by hand. Follows 49, 72, 73. Its body: it's kept up to date by itself, storage has one of its own, and the loudness it gives is the one to play at. From `assetcraft/project/manifest.py`, `tests/integration/test_manifest.py`.

Rules, all product:

72. confirmed: rule:code-told-only-what-project-has, Code is only told of what the project has. What it's told fits the copies that are there, never a draft or a newer version, and is the same on every computer. From `docs/format.md:551`, `tests/integration/test_manifest.py:85`.
73. confirmed: rule:state-given-whole, A state is given to code whole or not at all. While a piece isn't published or its copy is old, the state stays as it was, or is left out when that no longer fits, and the piece it waits for is named. From `docs/format.md:549`, `tests/integration/test_manifest.py:167,211,228`.
74. confirmed: rule:assets-never-share-a-place, Two assets never go to one place. A place that another asset has is refused. From `assetcraft/game/export.py:142-151`, `tests/integration/test_export.py:150`.

Concepts:

75. confirmed: concept:manifest, Manifest. The description of the published assets and states that the project's code reads. People never edit it. From `docs/format.md:491`.
76. confirmed: concept:project-copy, Project copy. The copy of a published asset that the project loads. From `docs/in-your-game.md:12-30`.

Gap:

77. confirmed: gap:larger-sequence-not-placed-for-code, Code can't tell where a character stands in a larger sequence, on 71. Inconvenient, possible, few. From `docs/in-your-game.md:201`. The agent can ask for it with `assetcraft show`, and the manifest doesn't have it.

Tradeoffs:

78. confirmed: tradeoff:project-copies-not-packed, Small sounds aren't joined in the project's own copies, on 70. Benefit: each copy is the published file. Drawback: a project with hundreds of sounds joins them in its own build. From `docs/in-your-game.md:146-153`.
79. confirmed: tradeoff:scenes-not-given-to-code, Code isn't given scenes, on 71. Benefit: who does what, and when, is the project's to decide. Drawback: a scene has to be built again by hand in the project's code. From `kit/assetcraft-scenes/SKILL.md`, under "Now make it work like this in the game".

A change to what's declared:

80. confirmed: rule:one-place-holds-up-no-other says that it's "published all the same" whatever place fails. When the project's own copy was changed by hand, nothing is published at all, on purpose. Say that it's about the places beside the project's own.

Left out, and why:

- The loudness in a state already has the balance in it, as a rule: it's how 71 says things, so it's in its body.
- A copy is the published file to the byte, as a rule: in the body of 70.
- Cue, as a concept: waits for States.

## 5. States and scenes

The features are 22 and 23 on the map. Confirmed and written, with alpha for all four. The docs in `docqet/` have the wording. From the deep pass at 89e12ce.

Feature 22 solves 35, and 23 solves 30. The area, 4, is written with them.

Capabilities, all used by 28 and 29, with alpha as their level: the main ways through are tested and CI runs them, but what a state and a scene can say grew lately (commit 7c86452).

81. confirmed: capability:put-together-state, Put a movement's effects and sounds together. An animation or a picture is put together with the effects and sounds that go with it, from any object, as one state. In 22. Follows 47, 86, 87, 88. From `docs/canvas.md:112-185`, `tests/unit/test_states.py`.
82. confirmed: capability:line-up-state, Line up a state's effects and sounds. When, where and how loud each piece comes on is changed, and every scene with that state shows it so. In 22. Follows 85, 87, 88. From `assetcraft/scenes/tune.py`, `tests/integration/test_scenes.py:79`.
83. confirmed: capability:stage-scene, Stage a moment of the project. It's said what's in it, where each thing stands and what each does, step by step. In 23. Follows 85 to 88. From `docs/format.md`, under Scenes, `tests/unit/test_scenes.py`.
84. confirmed: capability:play-scene, Play a scene. It's played with its sounds or stopped at any moment, and other versions are tried in it without changing what's written. In 23. Follows 46, 86. From `docs/canvas.md:187`, `tests/integration/test_canvas.py:125`.

Rules, all product:

85. confirmed: rule:waiting-moves-with-its-moment, What waits for a cue stays with it. It still comes at the cue after the movement is retimed or the cue is moved. From `docs/canvas.md`, under The editor, `tests/unit/test_states.py:209`.
86. confirmed: rule:unmade-asset-is-no-mistake, An asset that isn't made yet can already be used. In a state or a scene, it's shown as an outline with its name. From `docs/canvas.md`, under The scene editor, `tests/integration/test_scenes.py:128`.
87. confirmed: rule:breaking-change-refused, A change that would break a state or a scene is refused. Nothing is written, and what's in the way is said. An edit by hand isn't stopped, only reported. From `docs/canvas.md`, under Manage states, `assetcraft/project/change.py:131`, `tests/unit/test_changes.py`.
88. confirmed: rule:doc-change-keeps-the-rest, A change to a doc leaves the rest of it as it was, with people's notes and layout. Direction will follow it too. From `docs/canvas.md`, under Manage states, `tests/integration/test_scenes.py:79`.

Concepts:

89. confirmed: concept:state, State. An object's assets put together as they're seen and heard at once, such as a kick with its crash and its spark. Not a draft or published, and not a sequence, which is one animation.
90. confirmed: concept:scene, Scene. A moment of the project staged with several things in it, to see and hear them together. Not a game engine's scene: the project never loads it.
91. confirmed: concept:cue, Cue. A named moment in a movement, such as the hit, that effects and sounds can wait for. Its number counts the drawings, and not the sheet's frames.

Gap:

92. confirmed: gap:cue-fits-one-version, A cue fits only one version of a movement, on 82. While a movement is made again, its hit can be on another drawing, so the effects come at the wrong moment in the draft or in what's published. Inconvenient, possible, some. From `kit/assetcraft-organize/SKILL.md:180`, `assetcraft/canvas/game.py:126`.

Tradeoff:

93. confirmed: tradeoff:nothing-in-a-scene-reacts, Nothing in a scene reacts, on 83. Benefit: it shows exactly what was said, for any kind of project, which is a guess. Drawback: how something feels to play can't be tried. From `kit/assetcraft-scenes/SKILL.md:12`, `CLAUDE.md`, under `scenes/`.

A change to what's declared:

94. confirmed: rule:nothing-deleted-without-a-yes is about what can't be undone. On the canvas, a state goes at once, and Undo brings it back.

## 6. Canvas and close looks

The features are 21 and 24 on the map. Confirmed and written, with alpha for all four. The docs in `docqet/` have the wording. From the deep pass at 89e12ce.

Feature 21 solves 30 and 31, and 24 solves 40 and 35.

Capabilities, with alpha as their level: the main ways through are tested and CI runs them, but boards are new.

95. confirmed: capability:compare-assets-on-boards, Compare assets side by side. Used by 28, in 21. Follows 49, 99. From `docs/canvas.md:20-62`, `tests/integration/test_canvas.py`.
96. confirmed: capability:show-work-on-board, Show work on a board. The agent puts what it's asking about on a board, and gives the game maker the link to it. Used by 29, in 21. Follows 99 to 101. From `docs/canvas.md:71-95`.
97. confirmed: capability:look-closely, Look closely at what was made. One enlarged picture of an asset, a state, a scene or an object, with its frames numbered. Used by 29, in 24. Follows 102. From `docs/checking.md:12-40`, `tests/integration/test_look.py`.
98. confirmed: capability:check-sound-timing, Check when a sound is heard. When each sound of a state is first heard and loudest, and how far that is from the cue. Used by 29, in 24. From `docs/checking.md`, under Is the sound on time, `tests/unit/test_heard.py`.

Rules, all product:

99. confirmed: rule:only-this-computer-uses-the-canvas, Only this computer can use the canvas. No other computer and no website can see or change the project through it. From `assetcraft/canvas/server.py:148`, `tests/integration/test_canvas.py:84,92`.
100. confirmed: rule:agent-leaves-own-boards-alone, An agent leaves the user's own boards alone, but for one that it names. From `docs/canvas.md:74`.
101. confirmed: rule:board-links-keep-working, A link to a board goes on working, after it's renamed and after the canvas starts again. From `docs/canvas.md:87`, `tests/unit/test_canvas.py:22,82`.
102. confirmed: rule:close-look-numbers-can-be-used, A number read off a close look is the one to give back. Frames and places are counted as a change takes them. From `docs/checking.md`, `tests/integration/test_look.py:59`.

Concept:

103. confirmed: concept:board, Board. A named arrangement of things on the canvas, which a link can lead to. Kept on one computer, and never in the project. Not a scene, which plays.

Gap:

104. confirmed: gap:moved-view-shifts-places, Places are off once a scene's view has moved, on 97. Inconvenient, possible, few, and it affects 102. From `kit/assetcraft-scenes/SKILL.md:160`.

Tradeoffs:

105. confirmed: tradeoff:nothing-published-on-canvas, Nothing is published on the canvas, on 95. Benefit: one way to publish, with the agent's checks. Drawback: the versions to keep have to be said to the agent. From `docs/canvas.md:13`.
106. confirmed: tradeoff:close-look-skips-frames, A close look leaves out frames of a long animation, on 97. Benefit: each one is large enough to read. Drawback: a fault in one that's left out isn't seen. From `assetcraft/project/look.py:28,44`.

## 7. Sound

The features are 13 to 17 on the map. Confirmed and written with the area, 2, and with alpha for all ten. The docs in `docqet/` have the wording. From the deep pass at a0358e3.

Problems, felt by 28:

107. confirmed: problem:voice-changes-between-lines, A new voice in every line. Each line I have spoken comes out as a different person, so a character has no voice of its own. Inferred from `kit/assetcraft-sound-voices/SKILL.md:21`.
108. confirmed: problem:music-starts-over, Music that audibly starts over. When a track or the rain repeats, there's a gap or a jump that everyone hears. Inferred from `docs/making.md`, under Backgrounds, menus and music.

Feature 13 solves problem:tries-cost-money. 14 solves that and 108. 15 solves 107. 16 solves problem:small-change-starts-over. 17 solves problem:sounds-unevenly-loud.

Capabilities, with alpha as their level: the main ways through are tested and CI runs them, but with a stand-in for the models, and filters and layers are new. All used by 29, and 118 by 28 too:

109. confirmed: capability:make-sound-effect, Make a sound effect. A noise is made from what makes it, what it does and how it ends, with several to choose from. In 13. Follows 119, 123. From `assetcraft/sound/generate.py:47`, `tests/integration/test_sounds.py`.
110. confirmed: capability:vary-sound-effect, Make variations of a sound effect. One that's heard often, such as a footstep, gets others a little different from it. In 13. Follows 119. From `assetcraft/sound/like.py`, `tests/integration/test_sounds.py:23`.
111. confirmed: capability:make-music, Make music. A piece is made from its style, instruments, mood, tempo and key, sung or not. In 14. Follows 119, 123. From `assetcraft/sound/generate.py:77`. No test runs it.
112. confirmed: capability:loop-sound, Make a sound repeat without a seam. Music, or a noise such as rain, is joined where two moments of it sound alike. In 14. Follows 122. From `assetcraft/sound/loop.py`, `tests/unit/test_loop.py`.
113. confirmed: capability:give-character-voice, Give a character a voice. A voice is designed from a description, picked by ear and saved, with filters when it's a robot's or a ghost's. In 15. Follows 120, 121. From `assetcraft/sound/voices.py:253`, `tests/integration/test_voices.py:44`.
114. confirmed: capability:speak-line, Have a character say a line. In 15. Follows 119, 120, 123. From `assetcraft/sound/voices.py:27`, `tests/integration/test_voices.py:49`.
115. confirmed: capability:cut-sound, Keep a part of a sound. One word of a line, or a hit without the silence before it. In 16. Follows 119, 122. From `assetcraft/sound/cut.py`, `tests/unit/test_cut.py`.
116. confirmed: capability:filter-sound, Change how a sound sounds. It's heard as over a radio, through a wall or in a cave. In 16. Follows 119, 122. From `assetcraft/sound/filters.py`, `tests/unit/test_filters.py`.
117. confirmed: capability:layer-sound, Put one sound on another. Beeps come between a droid's words, or a hum under them, as one sound. In 16. Follows 122. From `assetcraft/sound/layers.py`, `tests/unit/test_filters.py:97`.
118. confirmed: capability:balance-sounds, Balance the project's sounds. It's said how loud each sound is beside the others. In 17. Follows 119, rule:doc-change-keeps-the-rest. Its body: it goes for a sound wherever it plays, what a state or a scene says comes on top, and the code is told the result. From `assetcraft/project/balance.py`, `tests/integration/test_balance.py`.

Rules, all product:

119. confirmed: rule:sounds-made-equally-loud, Every sound is made equally loud, so the same volume means the same for all of them. A short, sharp one that would distort stays a little quieter, and that's said. From `CLAUDE.md`, under Rules, `assetcraft/sound/audio.py`, `tests/unit/test_level.py:36`.
120. confirmed: rule:character-keeps-its-voice, A character keeps its voice. Its lines are all in the one it was given, on any computer, until another is chosen. From `tests/integration/test_voices.py:49,73`.
121. confirmed: rule:real-voice-only-with-agreement, A real person's voice is only used with their written agreement, and is never shared with the project unless that's asked for. The agent's word is taken for the agreement. From `assetcraft/sound/voices.py:221,259`, `tests/integration/test_voices.py:103`.
122. confirmed: rule:sound-edits-make-another-version, Changing a sound makes another version, and the one it's from stays as it was. From `docs/making.md`, under Cut a sound, and Loudness.
123. confirmed: rule:made-on-own-computers, Everything is made on the user's own computers, so no try costs anything, and nothing needs a paid service. Art will follow it too. From `CLAUDE.md`, under Rules, `README.md:92`.

Concept:

124. confirmed: concept:saved-voice, Saved voice. A voice that lines are spoken in again and again, with any filters that make it a robot's or a giant's. Not a line, which is an asset.

Gaps:

125. confirmed: gap:lyrics-always-english, Lyrics are taken as English, on 111. Those in another language are sent as English too, though speech takes others. Inconvenient, possible, few. From `assetcraft/sound/generate.py:89`.
126. confirmed: gap:no-tune-in-two-versions, A tune can't come back in another piece, on 111. A calm and a tense version of one theme can't be made. Inconvenient, possible, some. From `kit/assetcraft-sound-music/SKILL.md:63`.
127. confirmed: gap:outside-sound-not-taken-in, A sound made elsewhere can't be taken in as it is, on capability:add-outside-art, which is only for pictures. A changed copy can be, as a sound effect, so bought music or a recorded line is taken for a noise. Inconvenient, possible, some. Seen by running it.

Tradeoff:

128. confirmed: tradeoff:sound-effects-license-has-a-limit, Sound effects come with a revenue limit, on 109 and 110. Their model's free license ends at USD 1M a year, and may ask for registration. Benefit: good effects in about a second on one's own computer. Drawback: a project that earns more needs another license. From `README.md:135`, `docs/comfyui.md:58`.

Left out, and why:

- Making a quieter copy of a sound: it's in the body of 118, whose balance is the usual way.
- Deleting a saved voice, and changing its filters: parts of 113.

## 8. Direction

The features are 18 to 20 on the map. Confirmed and written with the area, 3, and with alpha for all but 135, a prototype. The docs in `docqet/` have the wording. From the deep pass at d7b87af.

Feature 18 solves problem:mismatched-set. 19 solves problem:too-much-to-read. 20 solves problem:unsure-what-is-needed.

Capabilities, with alpha as their level but for 135: the main ways through are tested and CI runs them.

129. confirmed: capability:describe-project, Say what everything has to fit. The theme, look, colors, movement and sound are written down, and what to avoid, for the whole project, a part of it, or one character. In 18. Used by 28 and 29. Follows rule:doc-change-keeps-the-rest, rule:breaking-change-refused, 137. From `docs/workflow.md`, under Describe your project, `tests/integration/test_changes.py:20`.
130. confirmed: capability:learn-what-fits, Learn what an asset has to fit. All that's written for the project, its parts and the character itself comes together before anything is made. In 18. Used by 29. Follows 136, 137. From `assetcraft/project/show.py`, `tests/integration/test_docs.py:56`.
131. confirmed: capability:check-descriptions, Check what's written about the project. Mistakes in it are found, and where it and the files don't agree. In 18. Used by 28 and 29. Follows none. From `assetcraft/project/validate.py:23`, `tests/unit/test_validate.py`.
132. confirmed: capability:rename-in-project, Rename something in the project. A character, a group, a scene or a state gets another name everywhere it's written. In 18. Used by 28 and 29. Follows rule:doc-change-keeps-the-rest. From `assetcraft/project/rename.py`, `tests/integration/test_docs.py:97`.
133. confirmed: capability:find-asset, Find an asset. By any words in its name, its description or what it was made from, with how it was made and what the project has. In 19. Used by 29. Follows 138, 139. From `assetcraft/project/find.py`, `tests/integration/test_docs.py:86`.
134. confirmed: capability:see-what-is-left, See what's left to do. What's between now and a finished set, for the project, a character, a state or a scene, and how each thing is done. In 19. Used by 28 and 29. Follows 138. From `assetcraft/project/left.py`, `tests/integration/test_left.py`.
135. confirmed: capability:recommend-assets, Get ideas for what something needs. A numbered list of described assets, to pick from. In 20. Used by 28. Follows 137, 140. Prototype: it's all instructions for the agent, and nothing checks it. From `kit/assetcraft-recommend/SKILL.md`, `docs/workflow.md`, under When you don't know what it needs.

Rules, all product:

136. confirmed: rule:nearer-adds-to-wider, What's said of a part adds to what's said of the whole. A character has to fit the project, each group it's in, and its own description. Colors are the exception: only the nearest are used. From `assetcraft/project/show.py`, `show_style`, `tests/unit/test_docs.py:72`.
137. confirmed: rule:user-word-wins, What the user says wins over what's written, and over how the project works now. From `kit/assetcraft-recommend/SKILL.md`, under What counts most. It's only told to agents, and no code holds it.
138. confirmed: rule:status-told-by-files, Whether an asset is published is told by its files, and is never written down, so it can't be wrong. One with nothing on this computer is only said to be not published, since someone else may have drafts of it. From `CLAUDE.md`, under Rules, `tests/integration/test_docs.py:65`.
139. confirmed: rule:short-list-says-so, A list that leaves something out says so, with how much and how to find it. What still needs doing comes first. From `assetcraft/project/find.py:75-94`, `tests/unit/test_find.py`.
140. confirmed: rule:nothing-made-before-picked, Nothing that's only suggested is made before the user has picked it. From `kit/assetcraft-recommend/SKILL.md`. It's only told to agents, and no code holds it.

Concepts:

141. confirmed: concept:asset, Asset. One thing that the project loads: a picture, an animation, an effect, a sound or a line. It can have many versions, and is still one asset.
142. confirmed: concept:object, Object. One character, place, thing or screen, with all of its assets. Not a thing in the project's code.
143. confirmed: concept:collection, Collection. Any group of objects that the user divides the project up by, such as a level or the enemies. An object can be in several, or in none.

Gaps:

144. confirmed: gap:fit-is-not-checked, Nothing checks that what's made fits what's written, on 130. A sprite in other colors or a sound that was ruled out is only noticed by whoever looks or listens. Inconvenient, possible, some. From `assetcraft/project/show.py`, which only says it.
145. confirmed: gap:asset-cannot-be-renamed, An asset can't be renamed, on 132. A name that was picked too early stays, or the asset is made or taken in again. Inconvenient, possible, some. From `assetcraft/project/rename.py`, `rename_state`.
146. confirmed: gap:no-left-for-a-group, What's left can't be asked of one group, on 134, such as a level. It's asked of the whole project, or of each character in it. Inconvenient, possible, few. Seen by running it.

Left out, and why:

- Setting a project up: a step toward 129.
- Several projects in one repository: how 129 is delivered.
- Adding, changing and deleting states and scenes: 81 to 83.

## 9. Art, first half: pictures, interface art and code-drawn art

The features are 6, 7 and 12 on the map. Confirmed and written with the area, 1, and with alpha for 147 to 156. The docs in `docqet/` have the wording. From the deep pass at 3645a9e.

Feature 6 solves problem:generated-art-not-usable, problem:mismatched-set, problem:small-change-starts-over and problem:tries-cost-money. 7 solves problem:generated-art-not-usable and 157. 12 solves 157.

Capabilities, with alpha as their level: the main ways through are tested and CI runs them, with a stand-in for the model.

147. confirmed: capability:draw-picture, Draw a picture from a description. A character, an item or a background, with several to choose from, and other pictures to go by. In 6. Used by 29. Follows rule:made-on-own-computers, 160. From `assetcraft/pictures/image.py`, `kit/assetcraft-pixel-generation/SKILL.md`, under Versions to choose from.
148. confirmed: capability:turn-into-pixel-art, Turn a picture into true pixel art. A large picture loses its background and becomes a finished one in few colors, its own or another's. In 6. Used by 29. Follows 158, 159. From `assetcraft/pictures/pixelate.py`, `tests/integration/test_pictures.py:68,74`.
149. confirmed: capability:redraw-part-of-picture, Redraw a part of a picture. A hand, a color or something to add, with all the rest left as it is. In 6. Used by 29. Follows rule:partial-change-keeps-the-rest, 161. From `assetcraft/pictures/image.py`, `keep_changes`, `assetcraft/pictures/pixelate.py`, `pixelate_onto`, `tests/integration/test_remake.py`.
150. confirmed: capability:touch-up-picture, Fix a picture by hand. A few pixels, in a pixel art editor, and what's new in its colors is named. In 6. Used by 28 and 29. Follows 158, 161. From `assetcraft/game/touchup.py`, `docs/aseprite.md`, `tests/integration/test_remake.py`.
151. confirmed: capability:recolor-picture, Give a picture other colors. Each color for another, a range from dark to light, or an outline. In 6. Used by 29. Follows 158, 161. From `assetcraft/pictures/recolor.py`, `tests/integration/test_draw.py`.
152. confirmed: capability:make-scrolling-background, Make a background that scrolls without a seam. Each layer runs on into itself, and all of them can be watched going by at their own speeds. In 6. Used by 29. Follows 159, 161. From `assetcraft/pictures/backdrop.py`, `tests/integration/test_pictures.py`.
153. confirmed: capability:break-picture-in-stages, Show something breaking in stages. From whole to nearly gone, by what it's made of, with where it breaks told to the project's code. In 6. Used by 29. Follows 158, 160. From `assetcraft/pictures/damage.py`, `tests/integration/test_damage.py`.
154. confirmed: capability:make-button-states, Make all the states of a button. Normal, pointed at, pressed and disabled, from one drawing, so each is the same button. In 7. Used by 29. Follows 158. From `assetcraft/pictures/ui.py`, `button`, `tests/unit/test_ui.py`.
155. confirmed: capability:make-stretching-panel, Make a panel that fits any size. A panel, a frame or a bar whose corners stay as they were drawn. In 7. Used by 29. Follows 158. From `assetcraft/pictures/ui.py`, `panel`, `tests/unit/test_ui.py`.
156. confirmed: capability:draw-with-own-code, Draw with the project's own code. What has to be exact is drawn by code, which is kept with what it drew, to be changed and run again. In 12. Used by 29. Follows 158, 160, rule:published-asset-can-be-remade. Its body: code that stops halfway makes nothing, and what comes out as it's published isn't a draft again. From `assetcraft/game/drawn.py`, `tests/integration/test_draw.py`.

Not needed yet, so draft, both in 6 and used by 29:

164. confirmed: capability:make-tileset, Make a tileset. From `README.md`, under What it isn't.
165. confirmed: capability:draw-eight-directions, Draw a character in eight directions. From the same.

Problem, felt by 29:

157. confirmed: problem:model-draws-inexactly, "A model can't draw it exactly". I ask for the same thing with one part turned, or in an exact size, and a model draws something else each time. Inferred from `kit/assetcraft-pixel-code/SKILL.md:3`, `kit/assetcraft-pixel-ui/SKILL.md`, under The states.

Rules, all product:

158. confirmed: rule:finished-art-is-true-pixels, Every pixel of finished pixel art is solid or empty. Making it larger, turning it or recoloring it never blends two colors. From `docs/making.md`, under Art rules, `tests/unit/test_drawing.py`. An effect's soft glow is the exception.
159. confirmed: rule:drawn-art-has-a-standard-size, What a model draws is finished in a standard size, so everything in a project can be shown at one scale. Interface art, and what's drawn by code or made elsewhere, can be any size. From `assetcraft/shared/sizes.py`, `docs/making.md`, under Art rules.
160. confirmed: rule:same-request-same-art, The same request makes the same art again, down to the pixel, on the same computer. From `assetcraft/pictures/image.py`, `drawer`, `tests/unit/test_damage.py:54`, `tests/integration/test_damage.py`.
161. confirmed: rule:changed-picture-is-another-version, Changing a picture leaves the one it's from as it was. It's what rule:sound-edits-make-another-version is for sounds. The bugs that broke it were fixed first. From `assetcraft/pictures/pixelate.py`, `not_over`, `tests/integration/test_pictures.py:74`.

Tradeoff:

162. confirmed: tradeoff:stretching-loses-the-middle, on 154 and 155. What stretches keeps only its corners. Benefit: it fits any size with no pixel scaled. Drawback: a crack or a nail in the middle of an edge is lost, unless the button keeps its size. From `docs/making.md`, under Backgrounds, menus and music.

Gap:

163. confirmed: gap:drawing-code-is-not-confined, on 156. A project's drawing code can read, change and run anything on the computer, also when it came with a project from someone else. An effect's code can't, for that very reason (`docs/animation.md:66`). Damaging, possible, few. From `assetcraft/game/drawn.py`, `run`. It ran by itself when it was put back from what's published, and now it's only put there, to be read first. What it can do once it's run is the gap.

Left out, and why:

- Making a background transparent, and choosing how large a picture is: steps of 148.
- A shine over a title or a button: a small one of its own. It would be part of 154, in its body.
- Taking in art made elsewhere: 52, in Publishing.
- Rigs, overlays, sequences and effects: the second half.

## 10. Art, second half: animations, overlays, sequences and visual effects

The features are 8 to 11 on the map, with the wording there. From the deep pass at 9244af7.

Feature 8 solves problem:characters-change-shape and problem:small-change-starts-over. 9 solves problem:small-change-starts-over: another outfit is drawn once, and no movement is made again. 10 solves problem:model-draws-inexactly: what comes off and falls is the character's own pixels. 11 solves problem:tries-cost-money, and 181 if that's confirmed.

Capabilities, all used by 29, with alpha proposed as their level:

166. proposed: capability:animate-sprite, Animate a sprite. One picture becomes an attack, a walk or a wave from a description, with few drawings and holds where they count, or another try with one thing changed. In 8. Follows rule:made-on-own-computers, rule:drawn-art-has-a-standard-size, 175. From `assetcraft/animation/animate.py`, `make`, `assetcraft/animation/pixels.py`, `tests/unit/test_timing.py`. No test makes a clip, not even with a stand-in for the model.
167. proposed: capability:retime-animation, Change an animation's timing. Which drawings are kept and how long each is shown, in a second or two and without making it again. In 8. Follows rule:partial-change-keeps-the-rest. From `assetcraft/animation/animate.py`, `retime`, `assetcraft/animation/timing.py`, `tests/unit/test_timing.py`.
168. proposed: capability:touch-up-animation, Fix an animation by hand. A few wrong pixels in its drawings, in a pixel art editor, and what's new in its colors is named. In 8. Follows rule:finished-art-is-true-pixels, rule:partial-change-keeps-the-rest. From `assetcraft/animation/touchup.py`, `tests/integration/test_animation.py:60`.
169. proposed: capability:move-parts-of-picture, Move the parts of one picture. A machine, an animal or a person standing moves by poses that are written down, in the picture's own pixels. Its body: a person's walk made this way is stiff. In 8. Follows rule:finished-art-is-true-pixels, rule:same-request-same-art, rule:published-asset-can-be-remade. From `assetcraft/pictures/parts.py`, `tests/integration/test_rigs.py:54,67`.
170. proposed: capability:put-art-on-character, Put art on something that moves. Clothes, gear or dirt drawn once goes along with the body through all of its animations, or sits on a still picture. In 9. Follows rule:finished-art-is-true-pixels, 176. From `assetcraft/animation/overlay.py`, `assetcraft/animation/still.py`, `tests/integration/test_animation.py:25`, `tests/integration/test_still_overlay.py`.
171. proposed: capability:follow-spot, Know where a spot is in every frame. A hand or a muzzle is followed through the animations, so the project's code can put a light or an item there. In 9. Follows 176. From `assetcraft/animation/overlay.py`, `tests/integration/test_animation.py:32`, `tests/integration/test_still_overlay.py:138`.
172. proposed: capability:put-on-one-timeline, Make one animation of several things. A character falls apart or a chest spills its coins: pictures, animations and effects are thrown, moved and played together. What glows can be on a layer of its own. In 10. Follows rule:finished-art-is-true-pixels, rule:same-request-same-art, rule:published-asset-can-be-remade. From `assetcraft/animation/sequence.py`, `tests/integration/test_sequences.py:28`, `tests/e2e/test_effects.py:49`.
173. proposed: capability:use-ready-made-effect, Use a ready-made effect. An explosion, magic or weather is found by words, tried over the project's own art, recolored or cut short, and kept. In 11. Follows rule:made-on-own-computers. From `assetcraft/effects/effect.py`, `tests/e2e/test_effects.py:14,20`.
174. proposed: capability:write-own-effect, Write an effect of the project's own. When none fits, in code, and used like a ready-made one. What was made with it stays as it was when the code changes. In 11. Follows 177, rule:published-asset-can-be-remade. From `assetcraft/effects/own.py`, `tests/e2e/test_own_effect.py:56,66,85`.

Rules:

175. proposed: rule:animation-keeps-its-sprite, An animation keeps to the sprite it's made from. Every drawing is in the sprite's own colors, 40 at most, at its size, and it stands on the same line in each. Only a fix by hand can add a color, and that's said. Product. From `assetcraft/animation/pixels.py`, `to_pixels`, `docs/animation.md:12-13`.
176. proposed: rule:outdated-art-is-told, Art made to go with something is said to be out of date once that changes. It's never quietly shown as fitting. Product. From `assetcraft/animation/overlays.py`, `out_of_date`, `tests/integration/test_still_overlay.py:92`, `tests/e2e/test_life_of_an_asset.py:99`.
177. proposed: rule:effect-code-is-confined, An effect's code can't read the user's files or settings, or start a program, since it can come with somebody else's project. Technical. From `assetcraft/effects/pixelfx.py`, `node`, `tests/e2e/test_own_effect.py:16`.

Tradeoffs:

178. proposed: tradeoff:overlay-only-adds, on 170. Art that goes along is laid over the finished drawings. Benefit: it's drawn once, and is on every movement in seconds, without a model. Drawback: it can't take a part away, it stays stiff, and it tears where the body twists. From `kit/assetcraft-pixel-animation/SKILL.md`, under What it can't do, `docs/animation.md:40`.
179. proposed: tradeoff:effects-not-in-the-sheet, on 166 and 173. An effect that's tried on an animation isn't in the animation's own file. Benefit: it can be changed, moved or left out without touching the character. Drawback: the project's code has to play two things, lined up. From `assetcraft/animation/animate.py`, `sheet`.

Gaps:

180. proposed: gap:effect-code-can-use-network, on 174. An effect's code can reach the network, and so what else runs on this computer. Run: it got an answer from a server here. Damaging, unlikely, few. Node 25 is said to block it, which is untested. From `docs/animation.md:66`.
182. proposed: gap:slipped-art-not-always-told, on 170. Art can slip to another part of the body where it twists, and only some of that is warned about. Inconvenient, possible, some. From `kit/assetcraft-pixel-animation/SKILL.md`, under What it can't do.
183. proposed: gap:overlay-needs-animation-made-here, on 170 and 171. Art doesn't go along with movements made from parts, drawn by code or made elsewhere. On those it can only stay at one place. Inconvenient, possible, few. From the same.

Problem, felt by 28:

181. proposed: problem:hits-feel-weak, "Hits that feel like nothing". A hit, a pickup or a win happens, and nothing on the screen makes it feel like it did. Inferred from `kit/assetcraft-pixel-effects/SKILL.md:3`.

Left out, and why:

- Putting an effect on an animation: another way to what capability:line-up-state does, and it's in 173.
- Taking parts off a picture: a step to 172.
- Starting from another animation's last pose, and making an earlier try the current one again: parts of 166 and 167.
- One way only, with the code mirroring it: advice for the agent. capability:draw-eight-directions has the rest.

## Questions

Answered with the map and batch 1:

- A1. Answered: the game maker is the only person for now, and nothing in the docs only holds for games.
- A2. Answered: the coding agent is a persona.
- A3. Answered: several people could share a project, but not yet. No persona for it.
- A4. Answered: 31, 32, 34 and 38 are real pains.
- A5. Answered: installing it for agents is no feature.
- Deep pass: Publishing goes first.

Answered with batch 2:

- C1. Answered: so that one version is left, and nothing has to be tidied.
- C2. Answered: yes, a gap on 41.
- C3. Answered: it should be refused, a gap on 44.
- C4. Answered: alpha for all five.

Answered with batch 3:

- D1. Answered: not used with a real bucket yet, so prototype.
- D2. Answered: 43 and 44 solve problem:tries-piling-up, and 52 solves problem:existing-art-left-out.

Answered with batch 4:

- E1. Answered: leaving scenes out of what code is told is settled, so 79 is a tradeoff.
- E2. Answered: the five bugs found with Handoff were fixed.

Answered with batch 5:

- F1. Answered: a piece that starts after the first one is over is heard in a scene too.
- F2. Answered: the four bugs found with States and scenes were fixed.

Answered with batch 6:

- G1. Answered: so that there's one way to publish, with the agent's checks.
- G2. Answered: the six bugs found with Canvas and close looks were fixed.

Answered with batch 7:

- H1, B1. Answered: the written agreement is the team's own rule, as far as is known.
- H2, B4. Answered: the revenue limit is accepted, for good effects in about a second.
- H3. Answered: the five bugs found with Sound were fixed.
- B6. Answered: lyrics always being English is a gap, 125.

Answered with batch 8:

- I1. Answered: prototype for 135.
- I2. Answered: a gap, since colors at least could be checked.
- I3. Answered: the three bugs found with Direction were fixed.

Answered with batch 9:

- J1. Answered: code that comes back is read before it's run. What it can do then is a gap, 163.
- J2, B3. Answered: draft capabilities, 164 and 165, since nobody has needed them yet.
- J3. Answered: yes, 157 is a real pain.
- J4. Answered: the nine bugs found with the first half of Art were fixed.

Next: answers to batch 10, the second half of Art. It's the last. Open:

- K1. Is alpha right for all nine, also for 166, which no test runs up to the clip?
- K2. Is 181 a real pain?
- K3. Do the new bugs below get fixed first?
- K4. Two files that animating needs have no confirmed license (`docs/comfyui.md:54-55`), though `README.md:135` says that all allow commercial use. Should the README say so until it's looked up?

## Suspected bugs

From the second half of Art, all run at 9244af7 on a scratch copy:

- Files are written over without a word, against rule:hand-changes-not-lost: by `effect sheet -o`, `animate sheet -o` and `sequence -o` (`assetcraft/effects/effect.py`, `write_sheet`, `assetcraft/animation/animate.py`, `sheet`, `assetcraft/animation/sequence.py`, `make`), and by `parts cut`, which replaces a picture beside the rig that has a part's name (`assetcraft/pictures/parts.py`, `cut_off`).
- A sequence named as another asset's draft, such as an effect or an animation, replaces that draft (`assetcraft/animation/sequence.py`, `make`).
- `animate touchup` run again before `--done` writes a fresh page over the fixes (`assetcraft/animation/touchup.py`, `hand_out`).
- An overlay can be called what one of the character's animations is, and then neither is published without `--kind` (`assetcraft/animation/overlay.py`, `make`).
- An overlay's art that was refused stays, so with a wrong path the next try goes on with it, as if it were from last time (`assetcraft/animation/overlay.py`, `pictures`).
- Nonsense is taken: `retime --speed -1` makes every drawing one tick long, `retime --drawings -3` leaves one, `fx --at -4` starts at the beginning, and a sequence with `ms: 0` lasts no time.
- It crashes instead of saying what's wrong: `retime --drop x`, `fx --pos x`, `--fps 0`, `make --crop 1,2`, `touchup --done` once its file is gone, `effect preview --bg` with a picture that isn't there, a rig's part with half a box, and a sequence with words or half a place where numbers go.

These were read in the code, and none was run.

- Undo blames a restart of the canvas also when a change was only dropped after 200 newer ones (`assetcraft/canvas/undo.py:39`).
- After several assets are made at once, the link is to the first board that has any one of them (`assetcraft/canvas/link.py:215-218`).
- Two versions can have the same name: letters go by how many were made, whatever the others were renamed to. With A and B, and B renamed to C, the next is C too, and neither can be named by it (`assetcraft/game/made.py:86-98,232`).
- Throwing one of several versions away doesn't say that it's gone for good, though `docs/publishing.md:187` says so (`assetcraft/game/clean.py:185-201`).

Docs that contradict each other:

- `docs/animation.md:77` says a sequence only makes quarter turns. `docs/making.md:62` says any angle.
- `README.md:135` says all the models allow commercial use. `docs/comfyui.md:54-55` has two files whose license isn't confirmed.
