<h1 align="center">
  <img src="docs/logo/assetcraft-logo.svg" alt="assetcraft" width="560">
</h1>

**Ask your coding agent for pixel art, animations, effects and sounds, see them play together, and get them into your game.**
The models run on your own GPU, so there are no credits to buy.

![Two robots fight on a rooftop in the rain, with health bars, portraits, sparks and an explosion at the end](docs/images/fight.webp)

Everything in this fight was made with assetcraft, and its sounds, music and announcer too. It's in
[examples/robot-fight](examples/robot-fight/README.md), and you can play it without a GPU.

## Ask for it, look at it, say what to change

![Wrecker as a still sprite, then slamming its claw down, then with the floor cracking under it](docs/images/slam.webp)

> Animate Wrecker slamming its claw on the ground.

> Make the floor crack where it lands, with a huge metal sound.

It works with Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot CLI and Windsurf. Your agent makes a draft, looks at it frame by
frame, and shows it to you. Most changes don't start over. Here, the model had drawn a second claw between Wrecker's legs. The agent
took those two drawings out and used another from the same clip, in seconds and without the GPU:

![Four drawings before and after: the second claw is gone](docs/images/claw.webp)

Drafts never touch your game. Compare them with what it has now, listen to each version of a sound, and publish the ones you like:

![The review: the slam as it is now beside the new one, and three versions of its sound to pick from](docs/images/review.webp)

[Working with your agent](docs/workflow.md) follows one attack from the first sentence to the game.

## See your whole theme come together

A sprite that looks good alone can still look wrong in your game. `assetcraft canvas` opens everything you have in your browser, at its
true size. Put a hero beside the enemies, or play a scene: a short fight, an arrival, a boss falling apart, with its backdrop, effects,
interface and sound. That's where you notice that the hero disappears into the floor, or that the music is wrong for the place.

![The canvas: the rooftop fight, everyone in it, Volt's states, and the animation, sound and effect that his kick is made of](docs/images/canvas.webp)

Your theme, colors and rules are in short text files that your agent reads before it makes anything, so the tenth enemy fits the first.
[The canvas and scenes](docs/canvas.md) has the rest.

## Fit the pieces together by eye, and let your game read the numbers

A kick is an animation, a sound and a burst of sparks. In the editor, you drag the sparks to the boot and the sound to the frame that
hits:

![The editor: Volt's kick frame by frame, with its sound and its sparks on lines below, and the sparks placed at X 99, Y 91](docs/images/editor.webp)

assetcraft writes that into one JSON file for your code, along with every frame size, duration and hit frame:

```json
"volt/heavy-attack": {"loop": false, "ms": 961, "pieces": [
  {"asset": "volt/heavy"},
  {"asset": "volt/heavy-sound", "volume": 0.6, "starts": 250, "lasts": 1490, "on_frame": 3},
  {"asset": "combat/heavy-hit", "place": [99, 91], "starts": 310, "lasts": 871, "on_frame": 5}
]}
```

Move the sparks later, and your game follows without a change to its code. [In your game](docs/in-your-game.md) has how to load it, and
a small player that works in any browser.

## What it makes

| | |
| --- | --- |
| **Pictures** | Characters, items, icons and backgrounds, at standard sizes with true pixels |
| **Animations** | Attacks, walks, jumps and more from one sprite, about a minute each |
| **Effects** | 244 ready-made ones, such as explosions, magic and weather, or new ones written for your game |
| **Interface** | Buttons with all their states, and panels and bars that stretch |
| **Sound** | Effects, voices that stay the same in every line, and music that loops |
| **More from what you have** | Clothes and damage that move with a character, things that break apart, and stages of damage |

[What it can make](docs/making.md) shows how, and `/assetcraft-recommend` suggests what a character or place could use.

## What it isn't

- **A pixel art program.** You don't draw in it. You tell your agent what you want, look at what it made, and say what to change. To
  draw by hand, use an editor such as Aseprite. assetcraft works with [Aseprite](docs/aseprite.md), and takes in art you already have.
- **A game engine.** You get sprite sheets, sound files and a JSON file, for any engine. Scenes are previews, not levels.
- **A hosted service.** There's no account and no server of ours. You need a strong GPU, and to set up the models once.
- **Everything a game needs.** It makes no tilesets and no characters in eight directions.

## Is it for you?

- **Compared to an online generator**, you pay nothing per picture and the models run on your own computer, but you need the hardware. It also
  goes on after the first picture, to timing, sound, and how it all fits together.
- **Compared to running the models yourself**, the results are ready for a game: solid pixels, one palette, one size, a sprite sheet,
  and settings that are kept, so you can change an asset months later.
- **Compared to an artist**, it's a quick way to get art that fits together. It doesn't replace someone with a style of their own, and what's
  good is still for you to say.

## Start

To make things, you need an NVIDIA GPU with about 16 GB, [ComfyUI](docs/comfyui.md) with about 67 GB of models, Python 3.11 or newer,
uv or pipx, and Node.js 24. Looking around the example needs no GPU and no ComfyUI.

```bash
uv tool install git+https://github.com/exalynt/assetcraft
assetcraft install      # gives your agents its skills
assetcraft status       # says what's still missing
```

Then ask your agent: "Draw a small blue robot, 64 pixels tall, for my game."

[Getting started](docs/getting-started.md) goes through it step by step, on Windows with WSL too.

## Documentation

- [Getting started](docs/getting-started.md)
- [Working with your agent](docs/workflow.md)
- [The canvas, the editor and scenes](docs/canvas.md)
- [Looking closely, and what's left to do](docs/checking.md)
- [What it can make](docs/making.md)
- [Publishing, sharing and cleaning up](docs/publishing.md)
- [In your game](docs/in-your-game.md)
- [All pages](docs/README.md), with the file format, ComfyUI and its models, and how animations are made

## License

[MIT](LICENSE), for what's in this repository. What it runs has its own:

- **Models:** every one allows commercial use, but Stable Audio 3 only under USD
  1M annual revenue, and Stability may require registering for it. Check that
  before a sound effect ships. [docs/comfyui.md](docs/comfyui.md#models) has the
  license of each.
- **pixelfx:** MIT, copyright 2026 Patch and Hugo Duprez.
  `assetcraft/install/pixelfx-transparent-glow.patch` is a change to its code, from its
  [pull request 17](https://github.com/patch-gg/pixelfx/pull/17). A project that
  uses its effects needs its `LICENSE` and `NOTICE.md`.
