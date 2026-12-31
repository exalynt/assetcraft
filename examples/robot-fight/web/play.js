// Plays the states in assets.json, which assetcraft writes. There isn't a frame size, a time or a place in this code:
// it's all in that file, so when a kick is retimed or its spark is moved, and it's published, this plays it right.

const pictures = {}, spots = {}, sounds = {}, files = {};
let assets, states;

// Browsers play nothing before the first click. What would have been heard until then is left out, and not played late.
const speakers = new AudioContext();
let allowed = false;
addEventListener("click", () => { allowed = true; speakers.resume(); }, { capture: true });

export async function load(file) {
  const base = new URL(file, location);
  ({ assets, states } = await (await fetch(base)).json());
  for (const asset of Object.values(assets)) {
    for (const key of ["file", "points", "pack"]) if (asset[key]) asset[key] = new URL(asset[key], base).href;
  }
  return { assets, states };
}

/** A sound, from its own file or from the pack it's in, which is only loaded once. */
async function soundOf({ file, pack, at = 0, bytes }) {
  const from = pack ?? file;
  files[from] ??= fetch(from).then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(`${from}: ${r.status}`))));
  const all = await files[from].catch((e) => { delete files[from]; throw e; }); // so that it's tried again the next time
  if (!pack) delete files[from];
  return speakers.decodeAudioData(all.slice(at, bytes && at + bytes));
}

/** What a state needs, before it's drawn for the first time. */
export async function ready(name) {
  for (const { asset, follows } of states[name].pieces) {
    if (assets[asset].sheet && !pictures[asset]) {
      const picture = new Image();
      picture.src = assets[asset].file;
      await picture.decode();
      pictures[asset] = picture;
    }
    if (!assets[asset].sheet && (assets[asset].file || assets[asset].pack)) sounds[asset] ??= await soundOf(assets[asset]);
    if (follows && !spots[follows]) spots[follows] = await (await fetch(assets[follows].points)).json();
  }
}

/** Which frame of a sheet is shown after so many ms. */
function frameAt({ frames, loop }, ms) {
  if (loop) ms %= frames.reduce((sum, [, lasts]) => sum + lasts, 0);
  for (const [frame, lasts] of frames) if ((ms -= lasts) < 0) return frame;
  return frames.at(-1)[0];
}

/** How long ago a piece came on, or nothing when it isn't on. */
function since(state, piece, ms) {
  const { starts = 0, lasts = Infinity } = piece;
  if (ms < starts) return;
  const ago = piece.each_round ? (ms - starts) % state.ms : ms - starts;
  return ago < lasts || (state.loop && !piece.each_round) ? ago : undefined;
}

/** Moves and turns whatever is drawn next, as a piece does at this moment, around x, y. */
function move(ctx, { turn = 0, sways = { ms: 1 } }, ms, x, y) {
  const { by = [0, 0], turn: swing = 0, after = 0 } = sways, out = Math.sin((2 * Math.PI * (ms - after)) / sways.ms);
  ctx.translate(x + Math.round(by[0] * out), y + Math.round(by[1] * out));
  ctx.rotate(((turn + swing * out) * Math.PI) / 180);
  ctx.translate(-x, -y);
}

/** Draws a state as it is after so many ms, with the middle of its bottom at x, y. */
export function draw(ctx, name, ms, x, y, flip = false) {
  const state = states[name], [first, ...others] = state.pieces, { sheet } = assets[first.asset];
  const shown = frameAt(sheet, ms), body = first.asset.split("/")[1];

  const put = (asset, frame, left, top) => {
    const { width: w, height: h, columns } = assets[asset].sheet;
    ctx.globalCompositeOperation = assets[asset].light ? "lighter" : "source-over"; // light is added to what's behind it
    ctx.drawImage(pictures[asset], (frame % columns) * w, Math.floor(frame / columns) * h, w, h, left, top, w, h);
  };
  const putPiece = (piece) => {
    const ago = since(state, piece, ms), its = assets[piece.asset].sheet;
    if (ago === undefined || !its) return;
    let [px, py] = piece.place ?? [sheet.width / 2, sheet.height];
    if (piece.follows) {
      const spot = spots[piece.follows][body][shown], [dx, dy] = piece.offset ?? [0, 0];
      [px, py] = [spot.x + dx, spot.y + dy];
    }
    const [ox, oy] = its.origin ?? [its.width / 2, its.height], [turnX, turnY] = assets[piece.asset].pivot ?? [ox, oy];
    const left = Math.round(px - ox), top = Math.round(py - oy);
    ctx.save();
    move(ctx, piece, ms, left + turnX, top + turnY);
    put(piece.asset, frameAt(its, ago), left, top);
    ctx.restore();
  };

  ctx.save();
  ctx.imageSmoothingEnabled = false; // so that a turned picture keeps its pixels
  ctx.translate(x, y);
  if (flip) ctx.scale(-1, 1); // the whole state at once, so the spark stays on the fist
  ctx.translate(-sheet.width / 2, -sheet.height);
  move(ctx, first, ms, ...(assets[first.asset].pivot ?? sheet.origin ?? [sheet.width / 2, sheet.height])); // and all that goes with it
  others.filter((p) => p.behind).forEach(putPiece);
  put(first.asset, shown, 0, 0);
  others.filter((p) => !p.behind).forEach(putPiece);
  ctx.restore();
}

/** Plays the sounds that begin between two moments of a state. */
export function sound(name, before, now) {
  const state = states[name];
  for (const piece of state.pieces) {
    if (!sounds[piece.asset] || !allowed) continue;
    const { starts = 0 } = piece;
    const times = (ms) => (ms < starts ? 0 : piece.each_round ? 1 + Math.floor((ms - starts) / state.ms) : 1);
    if (times(now) > times(before)) {
      const source = new AudioBufferSourceNode(speakers, { buffer: sounds[piece.asset] });
      source.connect(new GainNode(speakers, { gain: piece.volume ?? 1 })).connect(speakers.destination);
      source.start();
    }
  }
}

/** When all of a state is over, with the pieces that last longer than its animation. */
export const over = (name) =>
  Math.max(states[name].ms, ...states[name].pieces.filter((p) => assets[p.asset].sheet).map((p) => (p.starts ?? 0) + (p.lasts ?? 0)));
