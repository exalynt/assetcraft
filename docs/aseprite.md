# Aseprite

[Aseprite](https://www.aseprite.org/) is an editor for pixel art. It's optional:
every skill and command works without it. When it's there, `assetcraft` and your
agent use it where a drawing is fixed by hand.

| What's there | `assetcraft animate touchup` | Who fixes the pixels |
| --- | --- | --- |
| Aseprite and its MCP server | writes `touchup.aseprite`, a frame for each drawing, with its timing | your agent in Aseprite, or you |
| Aseprite | the same, or a PNG with `--png` | you in Aseprite, or your agent in the PNG |
| Neither | writes `touchup.png`, the drawings side by side | your agent, or you in any editor |

`touchup --done` takes either file back, with the same checks. With the MCP, your
agent can also paint an overlay on a layer of its own, over the character.

What the MCP adds is that your agent sees the drawings enlarged, with a grid and
coordinates, sees one frame through the next, and changes exact pixels, colors and
areas. With a PNG it writes a small script for each of those.

## Where it's looked for

1. `ASEPRITE_PATH`, the program itself. Its MCP server goes by the same name.
2. `aseprite` on your `PATH`.
3. Where it or Steam usually installs it: on Windows, also from WSL, on a Mac and on Linux.

`assetcraft status` says what it found.

## Its MCP server

Your agent asks before it adds this, and `assetcraft install` never does, since it's
someone else's code: [diivi/aseprite-mcp](https://github.com/diivi/aseprite-mcp),
MIT. assetcraft was tried with commit adf2f27, from WSL with Aseprite on Windows.
Read what changed before moving to a newer one. It can run any script in Aseprite,
which can read and write your files. It also has a preview server that anyone on
your network can reach while it's on, so the skills say not to start it.

It needs [uv](https://docs.astral.sh/uv/), which gets the Python 3.13 it runs on.
Put it on the computer your agent runs on. With an agent in WSL, that's in WSL, in
your home directory there and not under `/mnt/c`:

```bash
git clone https://github.com/diivi/aseprite-mcp ~/aseprite-mcp
git -C ~/aseprite-mcp checkout adf2f276804e1f0e10560f5646ac24fca5d84f7f
```

Then add it to your agent, with the path that `assetcraft status` prints. For Claude
Code and Codex:

```bash
claude mcp add --scope user --env ASEPRITE_PATH="/mnt/c/Program Files/Aseprite/Aseprite.exe" --transport stdio aseprite \
  -- uv --directory ~/aseprite-mcp run --frozen --no-dev -m aseprite_mcp

codex mcp add aseprite --env ASEPRITE_PATH="/mnt/c/Program Files/Aseprite/Aseprite.exe" \
  -- uv --directory ~/aseprite-mcp run --frozen --no-dev -m aseprite_mcp
```

Others take it in their own settings file, most of them in this form. Write whole
paths there, since `~` may not work:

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

Start a new session afterwards, so your agent has its tools.

If the tools say a file isn't found, the server is on Windows and the path is WSL's,
or the other way around. `touchup` prints both.
