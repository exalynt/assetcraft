# The assetcraft logo

The mark is a streak of six pixels in a square, running blue to orange, inside a
square border with the same colors, a little lighter. The gap between the border and the
pixels is about one and a half times as wide as the border, so they never touch. The wordmark
is ASSETCRAFT in blocky, upright letters with sharp corners, drawn for it rather than set in a
font. The A and C are bigger than the rest, and every letter is filled with one gradient from
blue to orange. Each letter has a line of its own around it, at a gap as wide as the line, in
the same gradient made lighter, most of all at the blue end, so the blue letters still stand
out on the dark ground. The mark is built the same way: something solid, a gap, then a border.
The letters are outlines, so no font is needed to show them.

| File | What it is |
| ---- | ---------- |
| `assetcraft-logo.svg`, `.png` | The mark and the wordmark together. The README uses this one. |
| `assetcraft-wordmark.svg`, `.png` | The wordmark alone |
| `assetcraft-mark.svg` | The mark alone. At 64 px and below use the PNGs, which are drawn pixel by pixel for those sizes |
| `assetcraft-mark-<size>.png` | The mark at 16, 32, 48, 64, 128, 256 and 512 px, on transparency. 16 to 64 are drawn on the pixel grid, the rest come from the SVG |
| `favicon/` | `favicon.ico` (16, 32, 48, from the pixel-grid PNGs), `favicon.svg`, `apple-touch-icon.png` (180, on the dark ground), the Android icons and `site.webmanifest` |
| `social-preview.png` | 1280×640, for the repository's social preview in its GitHub settings |
| `colors.json`, `colors.css` | The colors and the three gradients, as data and as CSS custom properties |

These are the only copies to change. The canvas's page takes its logo, mark and favicon from here when
it's built, so after changing one, run `npm run build` in `canvas/` and commit what it makes.

## Colors

| | |
| - | - |
| Blue | `#2563eb` |
| Sky | `#0ea5e9` |
| Cyan | `#22d3ee` |
| Peach | `#fdba74` |
| Orange | `#fb923c` |
| Deep orange | `#f97316` |
| Dark ground | `#080f1a` |

The mark's six pixels take one color each, in that order from the bottom left, and its
border runs through the same six from the bottom left to the top right, lightened the way the
wordmark's borders are.

The wordmark's gradient runs left to right: blue, sky and cyan up to the end of the C (0, 30% and
60%), then peach, orange and deep orange (71%, 85% and 100%). It turns through peach so the blue
and orange never mix into grey. The line around each letter follows the same stops, mixed with
white: half way at the blue end, down to about a seventh at the orange end.
