/* Going to what a link is to. assetcraft/canvas/link.py makes them, and says what can be after the #: one thing, or several with a comma between.
A link only shows something, and changes nothing in the project. */
import { close } from "./editor.ts";
import { canPlay, isEntry } from "./layout.ts";
import type { Of } from "./review.ts";
import { goToAll, goToObject, goToScene, goToVersions, refreshed, set, useCanvas } from "./store.ts";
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

/* Each of several is put on as it is, and nothing is opened. A review is of one thing, so there's none among them. */
const idsOf = (goal: Goal) => ("play" in goal ? [goal.play] : "object" in goal ? [goal.object] : "versions" in goal ? goal.versions : []);

const read = (part: string) => {
  try {
    return decodeURIComponent(part);
  } catch {
    return part; // somebody typed a % in it
  }
};

/* What's in the address. It's gone from there then, so that opening the page again leaves the view where it was. */
function taken(): string[] {
  const to = location.hash.slice(1);
  if (!to || useCanvas.getState().asking) return []; // what's asked is over everything, and can be publishing
  history.replaceState(null, "", location.pathname);
  return to.split(",").map(read).filter(Boolean);
}

const goalsOf = (tos: string[]) => tos.map((to) => goalOf(useCanvas.getState().things, to));

/* Returns whether what's seen of the canvas is another part of it now. */
function follow(tos: string[]): boolean {
  const goals = goalsOf(tos);
  const found = goals.filter((goal): goal is Goal => !!goal);
  if (found.length === 1 && tos.length === 1) go(found[0]);
  else if (found.length) {
    close();
    goToAll(found.flatMap(idsOf));
  }
  set({ missing: tos.filter((_, n) => !goals[n]).join(", ") }); // after what's selected, which says that it's been seen
  return found.some((goal) => !("review" in goal));
}

/* Follows the link that the page was opened with, and those that come while it's open. Returns whether the first went somewhere, and how to stop. */
export function followLinks(): { linked: boolean; stop: () => void } {
  const another = async () => {
    const tos = taken();
    if (!tos.length) return;
    // What was only just made can still be missing from what the page knows.
    if (goalsOf(tos).some((goal) => !goal)) await refreshed().catch(() => {});
    follow(tos);
  };
  const changed = () => void another();
  addEventListener("hashchange", changed);
  // Once they go on with something else, there's no need to say it anymore.
  const unsaid = useCanvas.subscribe((s, before) => s.missing && s.selected !== before.selected && set({ missing: "" }));
  const tos = taken();
  return { linked: !!tos.length && follow(tos), stop: () => (removeEventListener("hashchange", changed), unsaid()) };
}
