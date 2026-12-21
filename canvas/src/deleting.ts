/* What Delete can mean of an asset, so that whoever picks one of its drafts on the canvas can delete only that. */
import type { Asset, Item } from "./types.ts";

/* Only this version, all of its drafts, or the asset with everything that there is of it. */
export type Way = "version" | "drafts" | "all";

/* The first is what was picked. Those that would come to the same aren't both there. */
export function waysToDelete(asset: Pick<Asset, "kind" | "status" | "listed" | "hasDrafts" | "items">, item: Item | null): Way[] {
  const drafts = asset.items.filter((i) => i.draft).length;
  const ways: Way[] = [];
  if (item?.draft && drafts > 1 && asset.kind !== "overlay") ways.push("version"); // an overlay's files are all of one version
  if (asset.hasDrafts && (asset.status === "published" || asset.listed)) ways.push("drafts");
  return !item?.draft ? ["all", ...ways] : [...ways, "all"];
}
