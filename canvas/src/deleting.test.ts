import { expect, it } from "vitest";
import { asset } from "./bog.ts";
import { waysToDelete } from "./deleting.ts";

const PAIN = asset("imp", "pain", "sfx", ["published", "pain-s1.mp3", "pain-s2.mp3"]);

it("is only the draft that was picked, unless they say that they mean more", () => {
  expect(waysToDelete(PAIN, PAIN.items[1])).toEqual(["version", "drafts", "all"]);
});
it("is all of it for what's published, or without a version", () => {
  expect(waysToDelete(PAIN, PAIN.items[0])).toEqual(["all", "drafts"]);
  expect(waysToDelete(PAIN, null)).toEqual(["all", "drafts"]);
});
it("leaves out what would come to the same", () => {
  const one = { ...asset("imp", "pain", "sfx", ["pain-s1.mp3"]), listed: false };
  expect(waysToDelete(one, one.items[0])).toEqual(["all"]);
  expect(waysToDelete({ ...one, listed: true }, one.items[0])).toEqual(["drafts", "all"]);
});
