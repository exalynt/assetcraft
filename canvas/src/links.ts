/* Going to what a link is to. assetcraft/canvas/link.py makes them, and says what can be after the #. A link only shows something, and changes nothing in the project. */
import { close } from "./editor.ts";
import { canPlay, isEntry } from "./layout.ts";
import type { Of } from "./review.ts";
import { goToObject, goToScene, goToVersions, refreshed, set, useCanvas } from "./store.ts";
import type { Entry, Thing } from "./types.ts";

export type Goal = { review: Of } | { play: string } | { object: string } | { versions: string[] };

const NAMED = /^([a-z0-9-]+)\/([a-z0-9-]+)(?:@(.+))?$/;
/* A version's file without its ending. What plays it can be its sheet. */
const stemOf = (e: Entry) =>
  e.item.file
    .split("/")
    .at(-1)!
    .replace(/\.[^.]*$/, "")
    .replace(/-sheet$/, "");

/* Null when there's nothing like that here, or nothing of it yet. A version that's gone since, as when it was published, is its asset. */
export function goalOf(things: Thing[], to: string): Goal | null {
  const has = (id: string) => things.some((one) => one.id === id);
  if (to === "review") return { review: null };
  if (to.startsWith("review:")) {
    const goal = goalOf(things, to.slice("review:".length));
    return goal && "play" in goal ? { review: goal.play } : goal && "object" in goal ? { review: goal.object } : null;
  }
  if (canPlay(to)) return has(to) ? { play: to } : null;
  const object = `object:${to.replace("object:", "")}`;
  if (has(object)) return { object };
  const [, id, name, version] = NAMED.exec(to) ?? [];
  if (!id) return null;
  const versions = things.filter((e): e is Entry => isEntry(e) && e.asset.object === id && e.asset.name === name);
  const one = versions.filter((e) => e.item.draft && stemOf(e) === version?.replace(/-sheet$/, ""));
  if (versions.length) return { versions: (one.length ? one : versions).map((e) => e.id) };
  const state = `object:${id}#${name}`;
  return has(state) ? { play: state } : null;
}

function go(goal: Goal) {
  if ("review" in goal) return set({ asking: { what: "review", of: goal.review } });
  close(); // the editor is over the canvas
  if ("play" in goal) goToScene(goal.play);
  else if ("object" in goal) goToObject(goal.object);
  else goToVersions(goal.versions);
}

const read = () => {
  try {
    return decodeURIComponent(location.hash.slice(1));
  } catch {
    return location.hash.slice(1); // somebody typed a % in it
  }
};

/* What's in the address. It's gone from there then, so that opening the page again leaves the view where it was. */
function taken(): string {
  const to = read();
  if (!to || useCanvas.getState().asking) return ""; // what's asked is over everything, and can be publishing
  history.replaceState(null, "", location.pathname);
  return to;
}

/* Returns whether what's seen of the canvas is another part of it now. */
function follow(to: string): boolean {
  const goal = goalOf(useCanvas.getState().things, to);
  set({ missing: goal ? "" : to });
  if (goal) go(goal);
  return !!goal && !("review" in goal);
}

/* Follows the link that the page was opened with, and those that come while it's open. Returns whether the first went somewhere, and how to stop. */
export function followLinks(): { linked: boolean; stop: () => void } {
  const another = async () => {
    const to = taken();
    if (!to) return;
    // What was only just made can still be missing from what the page knows.
    if (!goalOf(useCanvas.getState().things, to)) await refreshed().catch(() => {});
    follow(to);
  };
  const changed = () => void another();
  addEventListener("hashchange", changed);
  // Once they go on with something else, there's no need to say it anymore.
  const unsaid = useCanvas.subscribe((s, before) => s.missing && s.selected !== before.selected && set({ missing: "" }));
  const to = taken();
  return { linked: !!to && follow(to), stop: () => (removeEventListener("hashchange", changed), unsaid()) };
}
