import { expect, it, vi } from "vitest";
import { turn, useGuides } from "./guides.ts";

it("has the details stay minimized until they're maximized, also once the page is opened again", async () => {
  const kept = new Map<string, string>();
  vi.stubGlobal("localStorage", { getItem: (key: string) => kept.get(key) ?? null, setItem: (key: string, value: string) => kept.set(key, value) });
  const opened = async () => {
    vi.resetModules();
    return (await import("./guides.ts")).useGuides.getState().details;
  };
  expect(await opened()).toBe(true);
  turn("details");
  expect([useGuides.getState().details, await opened()]).toEqual([false, false]);
  turn("details");
  expect(await opened()).toBe(true);
  vi.unstubAllGlobals();
});
