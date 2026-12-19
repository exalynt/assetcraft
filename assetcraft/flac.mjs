// Reads a FLAC file, the only lossless sound ComfyUI gives back. WSL has no ffmpeg, and Python would take a minute for a song.
//   node flac.mjs in.flac out.f32     writes the samples, channel beside channel, and prints {rate, channels, samples}
// The file has a checksum of its samples, so a mistake here can't go unseen.
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";

const [input, output] = process.argv.slice(2);
const b = readFileSync(input);
let at = 0; // in bits

function bits(n) {
  let v = 0;
  while (n > 0) {
    const left = 8 - (at & 7), take = Math.min(left, n);
    v = v * 2 ** take + ((b[at >> 3] >> (left - take)) & ((1 << take) - 1));
    at += take;
    n -= take;
  }
  return v;
}
function signed(n) {
  const v = bits(n);
  return v >= 2 ** (n - 1) ? v - 2 ** n : v;
}
function zeros() {
  let n = 0;
  while (!((b[at >> 3] >> (7 - (at & 7))) & 1)) {
    if (at >> 3 >= b.length) throw new Error("the file ends too soon");
    n++;
    at++;
  }
  at++;
  return n;
}

if (b.toString("latin1", 0, 4) !== "fLaC") throw new Error(`${input} isn't FLAC`);
at = 32;
let info;
for (let last = 0; !last; ) {
  last = bits(1);
  const type = bits(7), length = bits(24), next = at + length * 8;
  if (type === 0) {
    at += 80;
    info = { rate: bits(20), channels: bits(3) + 1, depth: bits(5) + 1, samples: bits(36) };
    info.md5 = b.toString("hex", at >> 3, (at >> 3) + 16);
  }
  at = next;
}
const { channels, depth } = info;
const FIXED = [[], [1], [2, -1], [3, -3, 1], [4, -6, 4, -1]];

function residual(out, order, size) {
  const wide = bits(2) === 1 ? 5 : 4, parts = 2 ** bits(4);
  let i = order;
  for (let p = 0; p < parts; p++) {
    const rice = bits(wide), end = (p + 1) * (size / parts);
    if (rice === 2 ** wide - 1) {
      const n = bits(5);
      for (; i < end; i++) out[i] = n ? signed(n) : 0;
    } else
      for (; i < end; i++) {
        const v = zeros() * 2 ** rice + bits(rice);
        out[i] = v % 2 ? -(v + 1) / 2 : v / 2;
      }
  }
}

function subframe(size, width) {
  bits(1);
  const type = bits(6), wasted = bits(1) ? zeros() + 1 : 0;
  width -= wasted;
  const out = new Float64Array(size);
  if (type === 0) out.fill(signed(width));
  else if (type === 1) for (let i = 0; i < size; i++) out[i] = signed(width);
  else {
    const lpc = type >= 32, order = lpc ? type - 31 : type - 8;
    for (let i = 0; i < order; i++) out[i] = signed(width);
    let weights = FIXED[order], shift = 0;
    if (lpc) {
      const precision = bits(4) + 1;
      shift = signed(5);
      weights = Array.from({ length: order }, () => signed(precision));
    }
    residual(out, order, size);
    const scale = 2 ** shift;
    for (let i = order; i < size; i++) {
      let sum = 0;
      for (let j = 0; j < order; j++) sum += weights[j] * out[i - 1 - j];
      out[i] += Math.floor(sum / scale);
    }
  }
  if (wasted) for (let i = 0; i < size; i++) out[i] *= 2 ** wasted;
  return out;
}

const blocks = [];
let samples = 0;
while (at >> 3 < b.length - 2 && (!info.samples || samples < info.samples)) {
  if (bits(15) !== 0x7ffc) throw new Error("lost the place in the file");
  bits(1);
  const sizeCode = bits(4), rateCode = bits(4), layout = bits(4);
  at += 4;
  let first = bits(8);
  for (; first >= 0xc0; first = (first << 1) & 0xff) at += 8; // the frame's number, as long as UTF-8 makes it
  const size = sizeCode === 1 ? 192 : sizeCode < 6 ? 576 * 2 ** (sizeCode - 2) : sizeCode === 6 ? bits(8) + 1 : sizeCode === 7 ? bits(16) + 1 : 2 ** sizeCode;
  at += rateCode === 12 ? 8 : rateCode > 12 ? 16 : 0;
  at += 8;
  const block = [];
  for (let c = 0; c < channels; c++) block.push(subframe(size, depth + ((layout === 9 ? c === 0 : (layout === 8 || layout === 10) && c === 1) ? 1 : 0)));
  const [x, y] = block;
  if (layout === 8) for (let i = 0; i < size; i++) y[i] = x[i] - y[i];
  else if (layout === 9) for (let i = 0; i < size; i++) x[i] += y[i];
  else if (layout === 10)
    for (let i = 0; i < size; i++) {
      const sum = x[i] * 2 + (Math.abs(y[i]) % 2);
      [x[i], y[i]] = [(sum + y[i]) / 2, (sum - y[i]) / 2];
    }
  at = Math.ceil(at / 8) * 8 + 16;
  blocks.push(block);
  samples += size;
}

const bytes = Math.ceil(depth / 8), raw = Buffer.alloc(samples * channels * bytes), out = new Float32Array(samples * channels);
let n = 0;
for (const block of blocks)
  for (let i = 0; i < block[0].length; i++)
    for (let c = 0; c < channels; c++, n++) {
      raw.writeIntLE(block[c][i], n * bytes, bytes);
      out[n] = block[c][i] / 2 ** (depth - 1);
    }
if (!/^0+$/.test(info.md5) && createHash("md5").update(raw).digest("hex") !== info.md5) throw new Error("the samples don't match the file's checksum");
writeFileSync(output, out);
console.log(JSON.stringify({ rate: info.rate, channels, samples, checked: !/^0+$/.test(info.md5) }));
