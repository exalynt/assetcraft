/* A scene's sounds, each started to the millisecond. Nothing is heard while it's stopped or scrubbed through. */
import { fileUrl } from "./api.ts";
import type { Heard } from "./types.ts";

let context: AudioContext | null = null;
let going: AudioBufferSourceNode[] = [];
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
  for (const source of going) source.stop();
  going = [];
}

/* Start all that's heard from this moment of the scene on. */
export function soundFrom(sounds: Heard[], t: number) {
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
        source.connect(new GainNode(context, { gain: sound.volume })).connect(context.destination);
        source.start(when, into % buffer.duration);
        source.stop(when + lasts);
        going.push(source);
      })
      .catch(() => {});
  }
}
