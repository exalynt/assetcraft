// Joins small sounds into packs, so that a game with thousands of lines loads a few files. The sounds themselves aren't
// changed. Run it before each release:
//
//   node build.mjs [manifest] [folder]                  the manifest's folder, copied there with its sounds in packs
//   node build.mjs <manifest> <folder> --packs-only     only the packs and the manifest that says what's in them
//
// Without any, it makes build/ from web/, beside this file. An object's sounds go together, or as `packs` in its doc says,
// which the manifest has as each sound's `group`.

import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve, sep } from "node:path";
import { parseArgs } from "node:util";

const SMALL = 200_000; // bytes. A larger sound stays a file of its own
const LIMIT = 1_000_000; // bytes in one pack

const { values, positionals } = parseArgs({ allowPositionals: true, options: { "packs-only": { type: "boolean" } } });
const from = resolve(positionals[0] ?? join(import.meta.dirname, "web/assets.json"));
const folder = resolve(positionals[1] ?? join(import.meta.dirname, "build"));
const web = dirname(from), to = join(folder, basename(from));
if (to === from) throw new Error(`${folder} has the manifest that this reads. Give another folder.`);

const manifest = JSON.parse(readFileSync(from, "utf8"));

const packs = {}; // by what's needed together: an object, or a group of its sounds
const packed = new Set();
for (const [name, asset] of Object.entries(manifest.assets)) {
  if (!["sfx", "voice"].includes(asset.type) || !asset.file || asset.group === false) continue;
  const path = resolve(web, asset.file), sound = readFileSync(path);
  if (sound.length > SMALL) continue;
  if (!values["packs-only"] && !path.startsWith(web + sep)) throw new Error(`${path} isn't in ${web}. Use --packs-only.`);
  const object = name.split("/")[0];
  const those = (packs[asset.group ? `${object}.${asset.group}` : object] ??= []);
  if (!those.length || those.at(-1).bytes + sound.length > LIMIT) those.push({ bytes: 0, sounds: [] });
  const pack = those.at(-1);
  pack.sounds.push({ asset, sound, at: pack.bytes });
  pack.bytes += sound.length;
  packed.add(path);
}

if (!positionals[1]) rmSync(folder, { recursive: true, force: true }); // only its own build/: any other folder can have anyone's files in it
if (!values["packs-only"]) cpSync(web, folder, { recursive: true, filter: (path) => !packed.has(path) });
const place = join(folder, "packs");
for (const old of existsSync(place) ? readdirSync(place) : []) if (/-[0-9a-f]{10}\.bin$/.test(old)) rmSync(join(place, old));
mkdirSync(place, { recursive: true });
for (const [called, those] of Object.entries(packs)) {
  for (const { sounds } of those) {
    const all = Buffer.concat(sounds.map((s) => s.sound));
    // Named by what's in it, so browsers can keep it for good: a pack that changes gets another name.
    const file = `packs/${called}-${createHash("sha1").update(all).digest("hex").slice(0, 10)}.bin`;
    writeFileSync(join(folder, file), all);
    for (const { asset, sound, at } of sounds) {
      delete asset.file;
      Object.assign(asset, { pack: file, at, bytes: sound.length });
    }
  }
}
writeFileSync(to, JSON.stringify(manifest));
console.log(`${packed.size} sounds are in ${Object.values(packs).flat().length} packs, in ${place}`);
