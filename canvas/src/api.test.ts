import { afterEach, describe, expect, it, vi } from "vitest";
import { publish, watch, type Step } from "./api.ts";

const [TOAD, IMP] = ["toad/toad/sprite", "imp/imp/sprite"];
const came = (asset: string) => ({ asset, ok: true, to: [], left: {}, said: "" });
const picks = [TOAD, IMP].map((asset) => ({ asset, item: null }));

/* assetcraft answers with these pieces, however the network cut them, and then ends or breaks off. */
const answers = (pieces: string[], breaks = false, status = 200) => {
  const all = pieces.map((p) => new TextEncoder().encode(p));
  const body = new ReadableStream<Uint8Array>({
    pull(to) {
      const next = all.shift();
      if (next) to.enqueue(next);
      else if (breaks) to.error(new Error("gone"));
      else to.close();
    },
  });
  vi.stubGlobal("fetch", () => Promise.resolve(new Response(body, { status })));
};
const line = (step: object) => `${JSON.stringify(step)}\n`;

afterEach(() => vi.unstubAllGlobals());

describe("publishing", () => {
  it("tells each step as it comes, wherever its line is cut", async () => {
    const all = [{ asset: TOAD, doing: true }, came(TOAD), { asset: IMP, doing: true }, came(IMP)];
    const text = all.map(line).join("");
    answers([text.slice(0, 20), text.slice(20, 95), text.slice(95)]);
    const steps: Step[] = [];
    expect(await publish(picks, (s) => steps.push(s))).toEqual({ ok: true, done: [came(TOAD), came(IMP)] });
    expect(steps).toEqual(all);
  });
  it.each([true, false])("is unsure of what it never heard of", async (breaks) => {
    answers([line({ asset: TOAD, doing: true }), line(came(TOAD)), line({ asset: IMP, doing: true }), '{"asset'], breaks);
    const said = await publish(picks, () => {});
    expect(said.ok && said.done.map((d) => [d.asset, d.ok, !!d.unsure])).toEqual([
      [TOAD, true, false],
      [IMP, false, true],
    ]);
  });
  it("says why when it was refused", async () => {
    answers([JSON.stringify({ ok: false, said: "One of those isn't there anymore." })], false, 404);
    expect(await publish(picks, () => {})).toEqual({ ok: false, said: "One of those isn't there anymore." });
  });
});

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
