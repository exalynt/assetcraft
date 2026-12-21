/* A scene's sounds, each started to the millisecond. Nothing is heard while it's stopped or scrubbed through. */
import { fileUrl } from "./api.ts";
import type { Heard } from "./types.ts";

let context: AudioContext | null = null;
/* `own` is how loud it is where it's played, without the sound balance. */
let going: { source: AudioBufferSourceNode; gain: GainNode; asset: string; own: number }[] = [];
let turn = 0;
const loaded = new Map<string, Promise<AudioBuffer>>();

function load(sound: Heard): Promise<AudioBuffer> {
  const url = fileUrl(sound);
  let found = loaded.get(url);
  if (!found) {
    found = fetch(url)
      .then((r) => r.arrayBuffer())
      .then((data) => context!.decodeAudioData(data));
    found.catch(() => loaded.delete(url)); // it's tried again the next time
    loaded.set(url, found);
  }
  return found;
}

/* Have them ready, so that none is late. It has to come from a click, or the browser won't let them be heard. */
export async function ready(sounds: Heard[]) {
  context ??= new AudioContext();
  await context.resume().catch(() => {});
  await Promise.allSettled(sounds.map(load));
}

export function hush() {
  turn += 1;
  for (const { source } of going) source.stop();
  going = [];
}

/* What's heard now gets as loud as the sound balance says from now on. */
export function balanced(loudOf: (asset: string) => number) {
  for (const { gain, asset, own } of going) gain.gain.value = own * loudOf(asset);
}

/* Start all that's heard from this moment of the scene on. `loudOf` is how loud each asset is in the sound balance. */
export function soundFrom(sounds: Heard[], t: number, loudOf: (asset: string) => number) {
  hush();
  if (!context) return;
  const mine = turn;
  const start = context.currentTime;
  for (const sound of sounds) {
    if (sound.until <= t) continue;
    load(sound)
      .then((buffer) => {
        if (mine !== turn || !context) return;
        // Counted from when it was asked for, so one that took a moment to load isn't behind.
        const wait = (sound.at - t) / 1000;
        const when = Math.max(start + wait, context.currentTime);
        const into = when - (start + wait);
        const lasts = (sound.until - sound.at) / 1000 - into;
        if (lasts <= 0 || (!sound.loop && into >= buffer.duration)) return;
        const source = new AudioBufferSourceNode(context, { buffer, loop: sound.loop });
        const gain = new GainNode(context, { gain: sound.volume * loudOf(sound.asset) });
        source.connect(gain).connect(context.destination);
        source.start(when, into % buffer.duration);
        source.stop(when + lasts);
        going.push({ source, gain, asset: sound.asset, own: sound.volume });
      })
      .catch(() => {});
  }
}
