# Robot Fight

A one-on-one fight between two robots on a rooftop in a neon city, in a storm. All its art, sounds, music and voices were made with
assetcraft. It isn't a playable game, but an example to explore, change and copy from.

![Volt and Wrecker fight on a rooftop in the rain](../../docs/images/fight.webp)

You need [assetcraft](../../docs/getting-started.md#install), but no GPU.

## Watch the fight

```bash
git clone https://github.com/exalynt/assetcraft
cd assetcraft/examples/robot-fight
assetcraft canvas --scene fight
```

It opens in your browser. Turn your sound on and press play.

## Things to try

- **See what it's made of.** Press the round button beside the scene, then the one beside Volt, then the one beside *heavy attack*.
- **Move the sparks of Volt's kick.** Double-click *heavy attack*, and drag the sparks in the picture. Undo puts them back.
- **Make the kick slower.** This makes a draft, so the published version doesn't change:

  ```bash
  assetcraft animate retime volt/heavy --speed 0.8
  assetcraft clean volt/heavy --yes                    # delete the draft
  ```

- **See how an asset was made** with `assetcraft show wrecker/slam`, or everything that applies to Volt with `assetcraft show volt`.

## The web player

`web/` is a small page that plays everything both robots can do. Its code contains no frame sizes, times or positions. It reads them all
from `web/assets.json`, the manifest that assetcraft writes.

```bash
python3 -m http.server -d web 8000     # then open http://localhost:8000
```

[play.js](web/play.js) is about 120 lines, and you can copy it. [In your game](../../docs/in-your-game.md) explains how it works.

### Fewer files to load

```bash
node build.mjs                         # Node.js 20.11 or newer
python3 -m http.server -d build 8000
```

[build.mjs](build.mjs) makes `build/`, a copy of `web/` with each object's small sounds joined into packs. The page plays the same from either.
It takes other paths too, and `--packs-only` for builds such as Vite's, so you can copy it into your project.
[Many small sounds](../../docs/in-your-game.md#many-small-sounds) explains when that's worth it, and how.

## Files

| | |
| --- | --- |
| [.assetcraft/project.md](.assetcraft/project.md) | The theme, look, movement, sound and music |
| [.assetcraft/objects/](.assetcraft/objects/) | The robots, the arena, the interface, the announcer and what they share, each with its assets and states |
| [.assetcraft/scenes/fight.md](.assetcraft/scenes/fight.md) | The fight, step by step |
| `.assetcraft/published/`, `.assetcraft/sources/` | The finished files, and what they were made from |
| `.assetcraft/voices/` | The voices of Volt and the announcer, for making more lines |
| `web/` | The web player, with its own copies of the files |
| [build.mjs](build.mjs) | Makes `build/`, with the sounds in packs. Git ignores what it makes |
