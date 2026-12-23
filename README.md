<h1 align="center">
  <img src="docs/logo/assetcraft-logo.svg" alt="assetcraft" width="560">
</h1>

**Ask your coding agent for pixel art, animations, effects and sounds, preview them together, and add them to your game.**
The models run on your own GPU, so there are no credits to buy.

![Two robots fight on a rooftop in the rain, with health bars, portraits, sparks and an explosion at the end](docs/images/fight.webp)

Everything in this fight was made with assetcraft, including the sounds, music and announcer. Explore it in
[examples/robot-fight](examples/robot-fight/README.md), no GPU needed.

## Ask, look, adjust

![Wrecker as a still sprite, then slamming its fist down, then with the floor cracking under it](docs/images/slam.webp)

> Animate Wrecker slamming its fist on the ground.

> Make the floor crack where it lands, with a huge metal sound.

assetcraft works with Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot CLI and Windsurf. Your agent makes a draft, checks it
frame by frame, and shows it to you.

Then you say what to change. Here, Wrecker's claw doubled in size as it swung, so the agent made a new clip from a clearer description, in
about a minute:

![Four drawings before and after: the claw no longer grows as it swings](docs/images/claw.webp)

Many changes, such as holding the fist up for longer, take seconds and no GPU.

Drafts never touch your game. Compare them with the current version, listen to each take of a sound, and publish the ones you like:

![The review: the slam as it is now beside the new one, and three versions of its sound to pick from](docs/images/review.webp)

[Working with your agent](docs/workflow.md) follows one attack from the first request to the finished game asset.

## See everything together

A sprite that looks good alone can still look wrong in your game. `assetcraft canvas` opens all your assets in the browser at their true
size. Put a hero beside the enemies, or play a scene with its backdrop, effects, interface and sound. That's where you notice that the
hero disappears into the floor, or that the music doesn't suit the place. Whatever your agent shows you is on it, on a board of its own, with one link to all of
it.

![The canvas: the rooftop fight, everyone in it, Volt's states, and the animation, sound and effect that his kick is made of](docs/images/canvas.webp)

Your theme, colors and rules live in short text files that your agent reads before it makes anything, so the tenth enemy matches the
first. See [The canvas, the editor and scenes](docs/canvas.md).

## Line up the pieces, and let your game read the numbers

A kick is an animation, a sound and a burst of sparks. In the editor, drag the sparks to the boot and the sound to the frame where the
kick lands:

![The editor: Volt's kick frame by frame, with its sound and its sparks on lines below, and the sparks placed at X 99, Y 91](docs/images/editor.webp)

assetcraft writes the result to one JSON file for your code, along with every frame size, duration and hit frame:

```json
"volt/heavy-attack": {"loop": false, "ms": 961, "pieces": [
  {"asset": "volt/heavy"},
  {"asset": "volt/heavy-sound", "volume": 0.6, "starts": 250, "lasts": 1490, "on_frame": 3},
  {"asset": "combat/heavy-hit", "place": [99, 91], "starts": 310, "lasts": 871, "on_frame": 5}
]}
```

Move the sparks, and your game picks up the change with no new code. [In your game](docs/in-your-game.md) shows how to load the file, and
includes a small player that works in any browser.

## What it makes

| | |
| --- | --- |
| **Pictures** | Characters, items, icons and backgrounds, at standard sizes with true pixels |
| **Animations** | Attacks, walks, jumps and more from a single sprite, in about a minute each |
| **Effects** | 244 ready-made ones, such as explosions, magic and weather, or new ones written for your game |
| **Interface** | Buttons in all their states, and panels and bars that stretch |
| **Sound** | Effects, voices that stay consistent across lines, and music that loops |
| **Extras from existing art** | Clothes and damage that move with a character, objects that break apart, and stages of damage |

[What it can make](docs/making.md) has the details. If you don't know what a character or place needs, `/assetcraft-recommend` suggests
a list.

## What it isn't

- **A pixel art editor.** You describe what you want instead of drawing it. To draw by hand, use an editor such as Aseprite. assetcraft
  [works with it](docs/aseprite.md), and imports art you already have.
- **A game engine.** You get sprite sheets, sound files and a JSON file that work in any engine. Scenes are previews, not levels.
- **A hosted service.** There's no account and no server. You need a strong GPU, and you set up the models once.
- **Complete.** It doesn't make tilesets, or characters in eight directions.

## Is it for you?

- **Compared to an online generator**, it costs nothing per picture and also covers timing, sound and how everything fits together. You
  need the hardware, though.
- **Compared to running the models yourself**, the results are ready for a game: solid pixels, one palette, standard sizes and a sprite
  sheet. The settings are saved, so you can change an asset months later.
- **Compared to an artist**, it's a quick way to get art that matches. It doesn't replace someone with their own style, and you're still
  the judge of what's good.

## Start

To make assets, you need:

- an NVIDIA GPU with about 16 GB of memory
- [ComfyUI](docs/comfyui.md), with about 67 GB of models
- Python 3.11 or newer, with uv or pipx
- Node.js 24

To explore the example, you don't need the GPU or ComfyUI.

```bash
uv tool install git+https://github.com/exalynt/assetcraft
assetcraft install      # install the skills for your agents
assetcraft status       # check what's still missing
```

Then ask your agent: "Draw a small blue robot, 64 pixels tall, for my game."

[Getting started](docs/getting-started.md) covers each step, including Windows with WSL.

## Documentation

- [Getting started](docs/getting-started.md)
- [Working with your agent](docs/workflow.md)
- [The canvas, the editor and scenes](docs/canvas.md)
- [Checking your work](docs/checking.md)
- [What it can make](docs/making.md)
- [Publishing, sharing and cleaning up](docs/publishing.md)
- [In your game](docs/in-your-game.md)
- [All pages](docs/README.md), including the file format, ComfyUI and its models, and how animation works

## License

[MIT](LICENSE) for this repository. The models and effects it uses have their own licenses:

- **Models:** all of them allow commercial use, but Stable Audio 3 only below USD 1M in annual revenue, and Stability may require you to
  register. Check that before you ship a sound effect. [ComfyUI and its models](docs/comfyui.md#models) lists each license.
- **pixelfx:** MIT, copyright 2026 Patch and Hugo Duprez. assetcraft applies a patch to it,
  `assetcraft/install/pixelfx-transparent-glow.patch`, from its [pull request 17](https://github.com/patch-gg/pixelfx/pull/17). A project
  that uses its effects needs its `LICENSE` and `NOTICE.md`.
