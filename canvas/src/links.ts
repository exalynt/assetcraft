/*
 * Going to what's on a board. A link is to a board, as boards.ts says, and assetcraft/canvas/link.py puts things on one by the names that
 * `assetcraft look` takes, which are read here: an asset, one of its versions, an object, a state or a scene. That only shows something,
 * and changes nothing in the project.
 */
import { boardIn, came, opened, toBoard } from "./boards.ts";
import { close } from "./editor.ts";
import { canPlay, isEntry } from "./layout.ts";
import { goToAll, goToObject, goToScene, goToVersions, set, useCanvas } from "./store.ts";
import type { Entry, Thing } from "./types.ts";

export type Goal = { play: string } | { object: string } | { versions: string[] };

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
  close(); // the editor is over the canvas
  if ("play" in goal) goToScene(goal.play);
  else if ("object" in goal) goToObject(goal.object);
  else goToVersions(goal.versions);
}

/* Each of several is put on as it is, and nothing is opened. */
const idsOf = (goal: Goal) => ("play" in goal ? [goal.play] : "object" in goal ? [goal.object] : goal.versions);

const goalsOf = (tos: string[]) => tos.map((to) => goalOf(useCanvas.getState().things, to));

/* Put these on the board that's open. One is gone to, and several are put on together. */
// docqet:implements capability:show-work-on-board
export function follow(tos: string[]) {
  const goals = goalsOf(tos);
  const found = goals.filter((goal): goal is Goal => !!goal);
  if (found.length === 1 && tos.length === 1) go(found[0]);
  else if (found.length) {
    close();
    goToAll(found.flatMap(idsOf));
  }
  set({ missing: tos.filter((_, n) => !goals[n]).join(", ") }); // after what's selected, which says that it's been seen
}

/* Opens the board that the page was opened at, and those that links go to while it's open. Returns how to stop. */
export function followLinks(): () => void {
  const changed = () => {
    const id = boardIn(location.hash);
    if (!id || id === useCanvas.getState().board || toBoard(id)) return;
    // It can be newer than what the page knows.
    void came().then(() => toBoard(id) || set({ missing: `board:${id}` }));
  };
  addEventListener("hashchange", changed);
  // Once they go on with something else, there's no need to say it anymore.
  const unsaid = useCanvas.subscribe((s, before) => s.missing && s.selected !== before.selected && set({ missing: "" }));
  opened();
  return () => (removeEventListener("hashchange", changed), unsaid());
}
