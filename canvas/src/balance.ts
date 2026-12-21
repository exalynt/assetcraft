/* Changing the sound balance: it's heard at once, and written once whoever changes it lets go. All that's changed until then is one Undo. */
import { sayBalance } from "./edits.ts";
import { set, useCanvas } from "./store.ts";

const now = useCanvas.getState;
const REST = 600; // ms after the last step with a key

let timer = 0;
/* The object or the scene that it was changed in, while that's still to be written. */
let of: string | null = null;

/* How loud these are now, by their IDs. With `rests`, it's one of many small steps, which are written once they're over. */
export function setLoud(volumes: Record<string, number>, within: string, rests: boolean) {
  set((s) => ({ loud: { ...s.loud, ...volumes } }));
  of = within;
  clearTimeout(timer);
  if (rests) timer = window.setTimeout(() => void settleLoud(), REST);
}

/* Write what isn't written yet. */
export async function settleLoud() {
  const within = of;
  clearTimeout(timer);
  of = null;
  if (!within) return;
  const { loud, game } = now();
  const sounds = game!.assets.filter((a) => a.id in loud);
  const other = sounds.filter((a) => loud[a.id] !== a.volume);
  if (other.length) await sayBalance(Object.fromEntries(other.map((a) => [`${a.object}/${a.name}`, loud[a.id]])), within);
  // It's what the docs say now, or it couldn't be written. What was changed again since then stays.
  set((s) => ({ loud: Object.fromEntries(Object.entries(s.loud).filter(([id, volume]) => volume !== loud[id])) }));
}

/* What Undo does while something isn't written yet. Returns whether there was anything. */
export function dropLoud(): boolean {
  if (!of) return false;
  clearTimeout(timer);
  of = null;
  set({ loud: {} });
  return true;
}
