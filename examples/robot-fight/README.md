# Robot Fight

A one-on-one fight between two robots on a rooftop in a neon city, in a storm. All of its art, sounds, music and voices were made with assetcraft, by asking for
them. It isn't a game: it's here to look at, to try things on, and to copy from.

![Volt and Wrecker fight on a rooftop in the rain](../../docs/images/fight.webp)

You need [assetcraft](../../docs/getting-started.md#install), and no GPU.

## Watch the fight

```bash
git clone https://github.com/exalynt/assetcraft
cd assetcraft/examples/robot-fight
assetcraft canvas --scene fight
```

It opens in your browser. Press play, with your sound on.

## Things to try

- **See what it's made of.** Press the round button beside the scene, then the one beside Volt, and then the one beside *heavy attack*.
- **Move the sparks of his kick.** Double-click *heavy attack*, and drag them in the picture. Undo puts them back.
- **Make the kick slower**, which is a draft until you publish it:

  ```bash
  assetcraft animate retime volt/heavy --speed 0.8
  assetcraft clean volt/heavy --yes                    # throw the draft away again
  ```

- **Read what it was asked for.** `assetcraft show wrecker/slam` says how an asset was made, and `assetcraft show volt` all that Volt has to fit.

## Played from the manifest

`web/` is a small page that plays what both robots can do. Its code has no frame sizes, times or places in it: it reads them all from `web/assets.json`,
which assetcraft writes.

```bash
python3 -m http.server -d web 8000     # and open http://localhost:8000
```

[play.js](web/play.js) is about 100 lines, and yours to copy. [In your game](../../docs/in-your-game.md) explains it.

## What's where

| | |
| --- | --- |
| [.assetcraft/project.md](.assetcraft/project.md) | The theme, look, movement, sound and music |
| [.assetcraft/objects/](.assetcraft/objects/) | The two robots, the arena, the interface, the announcer, and what they share, each with its assets and states |
| [.assetcraft/scenes/fight.md](.assetcraft/scenes/fight.md) | The fight, step by step |
| `.assetcraft/published/`, `.assetcraft/sources/` | The finished files, and what they were made from |
| `web/` | The page, with its own copies of the files |
