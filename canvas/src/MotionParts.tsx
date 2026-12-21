/* The parts of the panel that say how something moves by itself: how it sways, turns and starts, and how it goes along with the view. */
import { NumLater } from "./Fields.tsx";
import { Part, Way } from "./Panel.tsx";
import type { Ease, Piece, PieceTried } from "./types.ts";

type Eases = { ease?: Ease; put: (ease: Ease | null) => void };

export function EaseWays({ ease, put }: Eases) {
  return (
    <div className="ways-of" role="group" aria-label="How it goes">
      <Way icon="minus" on={!ease} set={() => put(null)}>
        Evenly
      </Way>
      <Way icon="easeIn" on={ease === "in"} set={() => put("in")}>
        Starts slowly
      </Way>
      <Way icon="easeOut" on={ease === "out"} set={() => put("out")}>
        Ends slowly
      </Way>
      <Way icon="easeBoth" on={ease === "both"} set={() => put("both")}>
        Both
      </Way>
    </div>
  );
}

/* How many degrees it's turned to the right. Nothing is said of what isn't. */
export const Turned = ({ turn = 0, put }: { turn?: number; put: (turn: number | null) => Promise<unknown> }) => (
  <NumLater name="Turned" unit="°" step={5} decimals value={turn} set={(turn) => put(turn || null)} />
);

const FAR = 0.25;

/* Nothing is said of what goes by with the view, which is all of it unless it's said. */
export function Scrolls({ scroll = 1, put }: { scroll?: number; put: (scroll: number | null) => Promise<unknown> }) {
  const set = (scroll: number) => put(scroll === 1 ? null : scroll);
  return (
    <Part title="When the view moves">
      <div className="ways-of" role="group" aria-label="When the view moves">
        <Way icon="view" on={scroll === 1} set={() => void set(1)}>
          Goes by
        </Way>
        <Way icon="scene" on={scroll !== 1 && scroll !== 0} set={() => void set(FAR)}>
          Is nearer or farther
        </Way>
        <Way icon="spot" on={scroll === 0} set={() => void set(0)}>
          Stays in the picture
        </Way>
      </div>
      {scroll !== 1 && scroll !== 0 && (
        <>
          <NumLater name="Goes by" unit="times as far" step={0.05} min={0} decimals value={scroll} set={set} />
          <span className="soft">Below 1 is farther away, and above 1 is nearer.</span>
        </>
      )}
    </Part>
  );
}

const SLOWLY = 2600; // ms, about as long as a breath

/* `sways` of a state's piece. What the first one says is true of all of the state. */
export function Sways({ sways, all, put }: { sways: Piece["sways"]; all?: boolean; put: (what: PieceTried, nudged?: boolean) => Promise<void> | void }) {
  const [x, y] = sways?.by ?? [0, 0];
  /* What's left has to say how far it goes somehow, or it doesn't sway. */
  const set = async (what: { by?: [number, number]; turn?: number }) => {
    const next = { by: [x, y] as [number, number], turn: sways?.turn ?? 0, ...what };
    const by = next.by.some(Boolean) ? next.by : null;
    await put({ sways: by || next.turn ? { by, turn: next.turn || null } : null });
  };
  return (
    <Part title={all ? "All of it sways" : "Sways"}>
      <div className="ways-of" role="group" aria-label="Whether it sways">
        <Way icon="pause" on={!sways} set={() => void put({ sways: null })}>
          Keeps still
        </Way>
        <Way icon="sway" on={!!sways} set={() => void put({ sways: { by: [0, 2], ms: SLOWLY } })}>
          To and fro
        </Way>
      </div>
      {sways && (
        <>
          <span className="inline">
            By
            <NumLater name="X" value={x} set={(x) => set({ by: [x, y] })} />
            <NumLater name="Y" value={y} set={(y) => set({ by: [x, y] })} />
            <NumLater name="Turning" unit="°" decimals value={sways.turn ?? 0} set={(turn) => set({ turn })} />
          </span>
          <NumLater name="Once in" unit="ms" step={100} min={1} value={sways.ms} set={async (ms) => put({ sways: { ms } })} />
          <NumLater
            name="Later than others by"
            unit="ms"
            step={100}
            min={0}
            value={sways.after ?? 0}
            set={async (after) => put({ sways: { after: after || null } })}
          />
        </>
      )}
    </Part>
  );
}
