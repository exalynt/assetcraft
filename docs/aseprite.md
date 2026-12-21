# Aseprite

[Aseprite](https://www.aseprite.org/) is a pixel art editor. It's optional: every skill and command works without it. If you have it,
assetcraft and your agent use it to fix pixels by hand.

There are two commands, `assetcraft touchup` for a still picture and `assetcraft animate touchup` for an animation:

| You have | They write | Who fixes the pixels |
| --- | --- | --- |
| Aseprite and its MCP server | `touchup.aseprite`. For an animation, it has a frame for each drawing, with its timing | your agent in Aseprite, or you |
| Aseprite | the same, or a PNG with `--png` | you in Aseprite, or your agent in the PNG |
| Neither | `touchup.png`. For an animation, it has the drawings side by side | your agent, or you in any editor |

Run the same command with `--done` to take the fixed file back. Fix a character's sprite before you animate it, since every animation is
made from it.

With the MCP server, your agent sees the drawings enlarged with a grid and coordinates, can compare one frame with the next, and can
change exact pixels, colors and areas. It can also paint an overlay on its own layer. With a PNG, it has to write a small script for each
change.

## Where assetcraft looks for it

1. `ASEPRITE_PATH`, the path of the program. The MCP server uses the same variable.
2. `aseprite` on your `PATH`.
3. The usual install folders, including Steam's, on Windows, macOS and Linux. From WSL, it also checks Windows.

`assetcraft status` shows what it found.

## Set up the MCP server

The server is someone else's code, [diivi/aseprite-mcp](https://github.com/diivi/aseprite-mcp) (MIT), so `assetcraft install` never adds
it, and your agent asks first. assetcraft was tested with commit adf2f27, from WSL with Aseprite on Windows. Before you install or update
it, know that:

- It can run any script in Aseprite, which can read and write your files. Read the changes before you move to a newer commit.
- Its preview server is open to your whole network while it's on. The skills tell agents not to start it.

You need [uv](https://docs.astral.sh/uv/), which also downloads the Python 3.13 that the server runs on. Install the server on the computer
where your agent runs. If that's WSL, use your home directory there, not `/mnt/c`:

```bash
git clone https://github.com/diivi/aseprite-mcp ~/aseprite-mcp
git -C ~/aseprite-mcp checkout adf2f276804e1f0e10560f5646ac24fca5d84f7f
```

Then add it to your agent, with the path that `assetcraft status` prints. For Claude Code and Codex:

```bash
claude mcp add --scope user --env ASEPRITE_PATH="/mnt/c/Program Files/Aseprite/Aseprite.exe" --transport stdio aseprite \
  -- uv --directory ~/aseprite-mcp run --frozen --no-dev -m aseprite_mcp

codex mcp add aseprite --env ASEPRITE_PATH="/mnt/c/Program Files/Aseprite/Aseprite.exe" \
  -- uv --directory ~/aseprite-mcp run --frozen --no-dev -m aseprite_mcp
```

Most other agents take it in a settings file, in this form. Use full paths, since `~` may not work:

```json
{
  "mcpServers": {
    "aseprite": {
      "command": "uv",
      "args": ["--directory", "/home/you/aseprite-mcp", "run", "--frozen", "--no-dev", "-m", "aseprite_mcp"],
      "env": { "ASEPRITE_PATH": "/mnt/c/Program Files/Aseprite/Aseprite.exe" }
    }
  }
}
```

Start a new session afterwards, so that your agent loads the tools.

If the tools can't find a file, the server is probably on Windows and the path is for WSL, or the other way around. `touchup` prints both
paths.
