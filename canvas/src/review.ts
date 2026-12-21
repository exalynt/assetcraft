/*
 * What has changed since it was published, and what's picked of it in the review. None of it knows about React or the page. What's
 * picked is published by assetcraft/canvas/review.py.
 */
import type { Done, Step, Version } from "./api.ts";
import { isState } from "./layout.ts";
import type { Asset, Entry, Game, GameObject, Scene, State, Stood } from "./types.ts";

/* What a review is of, by its reference: a scene, an object or a state. Null is the whole project. */
export type Of = string | null;
type Known = { game: Game | null; entries: Entry[]; scenes: Stood[] };

/* An asset with drafts. `had` is what's published of it, `versions` are the drafts to pick from, and `known` is whether anything has it: a doc, or a state. */
export type Row = { asset: Asset; object: GameObject; had: Entry | null; versions: Entry[]; about: string; known: boolean };
/* What was ticked by hand or not, and which version was picked, by the asset's ID. */
export type Chosen = { on: Record<string, boolean>; version: Record<string, string> };

const BY_NAME = ["animation", "overlay", "sequence"]; // there's one draft of each, though an overlay has a file for each animation

/* Every asset that's seen or heard in a scene or a state, by their IDs, whoever's they are, and the spots that those follow. */
export const assetsIn = ({ newest: { still = [], script, spots = [] } }: Scene | State) =>
  new Set([...[...still, ...(script?.tracks ?? []), ...(script?.sounds ?? [])].map((t) => t.asset), ...spots]);

/* The assets that a review is of. An object has its own, and those of others that its states use. */
export function inside(scenes: Stood[], of: Of): (asset: Asset) => boolean {
  if (!of) return () => true;
  const one = scenes.find((s) => s.id === of);
  const id = of.replace("object:", "");
  const used = new Set((one ? [one] : scenes.filter((s) => isState(s.scene) && s.scene.object === id)).flatMap((s) => [...assetsIn(s.scene)]));
  return (asset) => used.has(asset.id) || (!one && asset.object === id);
}

export const toReview = ({ game, scenes }: Pick<Known, "game" | "scenes">, of: Of): Asset[] => {
  const its = inside(scenes, of);
  return (game?.assets ?? []).filter((a) => a.hasDrafts && its(a));
};

/* What there is to review, by its object: first the one it's of, and in each what's in no doc and no state last. */
export function rowsOf(known: Known, of: Of): Row[] {
  const objects = new Map((known.game?.objects ?? []).map((o) => [o.id, o]));
  const own = of?.replace("object:", "").split("#")[0];
  const entries = Map.groupBy(known.entries, (e) => e.asset.id);
  const rows = toReview(known, of).map((asset): Row => {
    const files = entries.get(asset.id) ?? [];
    const drafts = files.filter((e) => e.item.draft);
    const versions = BY_NAME.includes(asset.kind ?? "") ? drafts.slice(0, 1) : drafts;
    const old = files.filter((e) => !e.item.draft);
    const had = old.find((e) => e.item.on === versions[0]?.item.on) ?? old[0] ?? null;
    const users = known.scenes.filter((s) => assetsIn(s.scene).has(asset.id));
    return { asset, object: objects.get(asset.object)!, had, versions, about: aboutOf(users, objects, own), known: asset.listed || users.length > 0 };
  });
  const place = (r: Row) => (r.asset.object === own ? 0 : 2) + (r.known ? 0 : 1);
  return [...Map.groupBy(rows, (r) => r.asset.object).values()].flat().sort((a, b) => (a.object === b.object || own ? place(a) - place(b) : 0));
}

/* Where it's seen or heard. In the review of an object, the states of others that change with it are said apart from its own. */
function aboutOf(users: Stood[], objects: Map<string, GameObject>, own: string | undefined): string {
  const states = users.map((u) => u.scene).filter(isState);
  const called = (s: State) => `${objects.get(s.object)?.name ?? s.object}'s ${s.short}`;
  const mine = states.filter((s) => s.object === own);
  const others = states.filter((s) => s.object !== own);
  if (mine.length) return `In ${list(mine.map(called))}.${others.length ? ` Also changes ${list(others.map(called))}.` : ""}`;
  if (states.length) return `In ${list(states.map(called))}.`;
  const scenes = users.map((u) => u.scene.name);
  return scenes.length ? `In ${list(scenes)}.` : "";
}

/* The version that's published if it's ticked: the only one there is, or the one that was picked. */
export const picked = ({ asset, versions }: Row, { version }: Chosen): Entry | null =>
  versions.length === 1 ? versions[0] : (versions.find((e) => e.id === version[asset.id]) ?? null);

/* Whether it can be ticked. What there's only one of can be, even when it's nothing to look at. */
export const canTick = (row: Row, chosen: Chosen) => !!picked(row, chosen) || BY_NAME.includes(row.asset.kind ?? "");
export const isTicked = (row: Row, chosen: Chosen) => canTick(row, chosen) && (chosen.on[row.asset.id] ?? row.known);

export const versionsOf = (rows: Row[], chosen: Chosen): Version[] =>
  rows.filter((r) => isTicked(r, chosen)).map((r) => ({ asset: r.asset.id, item: picked(r, chosen)?.id ?? null }));

/* What publishing these does to the others. Only what's deleted has to be known before. */
export function footOf(rows: Row[], chosen: Chosen): string {
  const on = rows.filter((r) => isTicked(r, chosen));
  if (!on.length) return "Tick what your project should get.";
  const several = on.filter((r) => r.versions.length > 1);
  if (several.length > 1) return `The versions of ${list(several.map((r) => r.asset.name))} that you didn't pick are deleted for good.`;
  if (several.length) {
    const [{ asset, versions }] = several;
    const n = versions.length - 1;
    return `The ${n > 1 ? `${n} versions` : "version"} of ${asset.name} that you didn't pick ${n > 1 ? "are" : "is"} deleted for good.`;
  }
  return on.length < rows.length ? "What you don't tick stays a draft." : "";
}

/* How far each of them is while they're published, by the asset's ID. What isn't in it has to wait. */
export type Steps = Record<string, "doing" | "done" | "failed">;
export const after = (steps: Steps, step: Step): Steps => ({ ...steps, [step.asset]: "doing" in step ? "doing" : step.ok ? "done" : "failed" });

/* The one that's being published, and how many are behind it. */
export function goingOf(ticked: Row[], steps: Steps): { says: string; past: number } {
  const past = ticked.filter((r) => ["done", "failed"].includes(steps[r.asset.id])).length;
  const one = ticked.find((r) => steps[r.asset.id] === "doing");
  if (!one) return { says: "Publishing…", past };
  return { says: `Publishing ${one.asset.name}${ticked.length > 1 ? `, ${past + 1} of ${ticked.length}` : "…"}`, past };
}

/* Something that's left to do after publishing. `replace` is the asset whose copy the user can have replaced. */
export type Left = { title: string; says: string; path?: string; replace?: string };

export function leftOf(rows: Row[], done: Done[]): Left[] {
  const name = (d: Done) => rows.find((r) => r.asset.id === d.asset)?.asset.name ?? d.asset;
  const went = done.filter((d) => d.ok);
  const missing = went.filter((d) => !d.to.length && !Object.keys(d.left).length && !d.said).map(name);
  const unsure = done.filter((d) => d.unsure).map(name);
  const each = done.flatMap((d): Left[] => {
    if (d.unsure) return [];
    if (!d.ok) return [{ title: `${name(d)} wasn't published`, says: d.said }];
    if (d.said) return [{ title: `${name(d)} isn't in your project yet`, says: d.said }];
    const left = Object.keys(d.left);
    if (!left.length) return [];
    const ours = left.every((to) => d.left[to] === "changed");
    const says = ours
      ? "Someone changed your project's own copy by hand, so it was left as it is. Replacing it loses that change."
      : "Your project has another file there, so that was left as it is. Replacing it deletes that file.";
    return [{ title: `${name(d)} isn't in your project yet`, says, path: left.join(", "), replace: d.asset }];
  });
  if (unsure.length)
    each.unshift({
      title: `${list(unsure)} may not be published`,
      says: "assetcraft stopped answering before it was over. Run `assetcraft canvas` again: what wasn't published is still in the review.",
    });
  if (missing.length)
    each.push({
      title: `Your project has no copy of ${list(missing)}`,
      says: "Nothing says where your project loads it from. Ask your agent to write that in .assetcraft/project.md, as `export`.",
    });
  if (went.length) {
    const folders = foldersOf(went.flatMap((d) => d.to));
    each.push({
      title: "Nobody else has them yet",
      says: `Commit ${list([".assetcraft/", ...folders])}, and push. You can go back to a version once it's committed.`,
    });
  }
  return each;
}

/* The folder that all of these are in, or their own when that's only the project's. */
export function foldersOf(files: string[]): string[] {
  const paths = [...new Set(files.map((f) => f.split("/").slice(0, -1).join("/")))].map((f) => f.split("/"));
  if (!paths.length) return [];
  const [first, ...rest] = paths;
  const n = first.findIndex((part, i) => rest.some((p) => p[i] !== part));
  const shared = n < 0 ? first : first.slice(0, n);
  if (shared.join("")) return [`${shared.join("/")}/`];
  return [...new Set(paths.map((p) => p[0]))].map((p) => (p ? `${p}/` : "the copies beside it"));
}

export const list = (names: string[]) =>
  names.length > 4 ? `${names.slice(0, 3).join(", ")} and ${names.length - 3} more` : names.join(", ").replace(/, ([^,]*)$/, " and $1");
