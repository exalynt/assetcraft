import { describe, expect, it } from "vitest";
import { aboutOf } from "./kinds.tsx";
import type { Asset, Status } from "./types.ts";

const asset = (status: Status, drafts: number) =>
  ({ status, items: [...(status === "published" ? [{ draft: false }] : []), ...Array.from({ length: drafts }, () => ({ draft: true }))] }) as Asset;

describe("what's said of an asset", () => {
  it.each([
    ["published", 0, ""],
    ["published", 1, "newer draft"],
    ["published", 3, "3 newer drafts"],
    ["draft", 1, "draft"],
    ["draft", 2, "2 drafts"],
    ["not published", 0, "not published"],
  ] as const)("%s with %i drafts", (status, drafts, says) => {
    expect(aboutOf(asset(status, drafts))).toBe(says);
  });
});
