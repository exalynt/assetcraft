import { afterEach, describe, expect, it, vi } from "vitest";
import { watch } from "./api.ts";

afterEach(() => vi.unstubAllGlobals());

describe("watching for changes", () => {
  it("holds no connection while the page isn't seen, or a few tabs would leave none for the pictures", () => {
    const page = Object.assign(new EventTarget(), { hidden: false });
    const open = new Set<object>();
    class Source {
      onmessage?: (e: { data: string }) => void;
      constructor() {
        open.add(this);
      }
      close() {
        open.delete(this);
      }
      addEventListener() {}
    }
    vi.stubGlobal("document", page);
    vi.stubGlobal("EventSource", Source);
    const seen = (is: boolean) => {
      page.hidden = !is;
      page.dispatchEvent(new Event("visibilitychange"));
    };
    const stamps: string[] = [];
    vi.useFakeTimers();
    const asked = vi.fn(() => Promise.resolve());
    vi.stubGlobal("fetch", asked);
    const stop = watch(
      (stamp) => stamps.push(stamp),
      () => {},
      () => {},
    );
    expect(open.size).toBe(1);
    seen(false);
    expect(open.size).toBe(0);
    vi.advanceTimersByTime(60_000); // and it says it's still there
    expect(asked).toHaveBeenCalledWith("/api/here");
    seen(true);
    seen(true);
    expect(open.size).toBe(1);
    [...(open as Set<Source>)][0].onmessage!({ data: "7" });
    expect(stamps).toEqual(["7"]);
    stop();
    seen(true);
    expect(open.size).toBe(0);
    vi.useRealTimers();
  });
});
