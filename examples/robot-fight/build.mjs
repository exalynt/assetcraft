// Makes build/ from web/, with the small sounds of each object joined into packs, so that a game with thousands of lines
// loads a few files. The sounds themselves aren't changed. Run it before each release: node build.mjs

import { createHash } from "node:crypto";
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const WEB = join(import.meta.dirname, "web"), BUILD = join(import.meta.dirname, "build");
const SMALL = 200_000; // bytes. A larger sound stays a file of its own
const LIMIT = 1_000_000; // bytes in one pack

const manifest = JSON.parse(readFileSync(join(WEB, "assets.json"), "utf8"));

const packs = {}; // by object, since what's in one is mostly needed together
const packed = new Set();
for (const [name, asset] of Object.entries(manifest.assets)) {
  if (!["sfx", "voice"].includes(asset.type) || !asset.file) continue;
  const path = join(WEB, asset.file), sound = readFileSync(path);
  if (sound.length > SMALL) continue;
  const those = (packs[name.split("/")[0]] ??= []);
  if (!those.length || those.at(-1).bytes + sound.length > LIMIT) those.push({ bytes: 0, sounds: [] });
  const pack = those.at(-1);
  pack.sounds.push({ asset, sound, at: pack.bytes });
  pack.bytes += sound.length;
  packed.add(path);
}

rmSync(BUILD, { recursive: true, force: true });
cpSync(WEB, BUILD, { recursive: true, filter: (path) => !packed.has(path) });
mkdirSync(join(BUILD, "packs"));
for (const [object, those] of Object.entries(packs)) {
  for (const { sounds } of those) {
    const all = Buffer.concat(sounds.map((s) => s.sound));
    // Named by what's in it, so browsers can keep it for good: a pack that changes gets another name.
    const file = `packs/${object}-${createHash("sha1").update(all).digest("hex").slice(0, 10)}.bin`;
    writeFileSync(join(BUILD, file), all);
    for (const { asset, sound, at } of sounds) {
      delete asset.file;
      Object.assign(asset, { pack: file, at, bytes: sound.length });
    }
  }
}
writeFileSync(join(BUILD, "assets.json"), JSON.stringify(manifest));
console.log(`${packed.size} sounds are in ${Object.values(packs).flat().length} packs, in build/`);
