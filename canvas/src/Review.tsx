/* Everything that has changed, beside what the game has of it now, to pick what's published. And then what came of it, with what's left to do. */
import { useEffect, useMemo, useRef, useState, type CSSProperties, type SyntheticEvent } from "react";
import * as api from "./api.ts";
import { useUsed } from "./Frame.tsx";
import { Frames, Wave } from "./Frames.tsx";
import { Icon, KINDS, Line } from "./kinds.tsx";
import { Look } from "./Look.tsx";
import { trackOf, clock } from "./player.ts";
import {
  after,
  canTick,
  footOf,
  goingOf,
  isTicked,
  leftOf,
  list,
  rowsOf,
  versionsOf,
  type Chosen,
  type Left,
  type Of,
  type Row,
  type Steps,
} from "./review.ts";
import { Badge } from "./ReviewButton.tsx";
import { play, refreshed, set, useCanvas } from "./store.ts";
import type { Entry } from "./types.ts";
import "./loading.css";
import "./review.css";

const NONE: Chosen = { on: {}, version: {} };
const SILENT: api.Refused = { ok: false, said: "assetcraft doesn't answer." };
/* What was published, by the rows as they were then. */
type Went = { rows: Row[]; ticked: Row[]; done: api.Done[] };

export function Review({ of }: { of: Of }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const game = useCanvas((s) => s.game);
  const entries = useCanvas((s) => s.entries);
  const scenes = useCanvas((s) => s.scenes);
  const now = useMemo(() => rowsOf({ game, entries, scenes }, of), [game, entries, scenes, of]);
  const [chosen, setChosen] = useState(NONE);
  /* The rows while they're published, since each is gone from the others as soon as it is. */
  const [busy, setBusy] = useState<Row[] | null>(null);
  const [steps, setSteps] = useState<Steps>({});
  const [wrong, setWrong] = useState("");
  const [went, setWent] = useState<Went | null>(null);
  useEffect(() => dialog.current?.showModal(), []);

  const rows = busy ?? now;
  const ticked = rows.filter((r) => isTicked(r, chosen));
  const close = () => dialog.current?.close();
  const publish = async (e: SyntheticEvent) => {
    e.preventDefault();
    if (busy || !ticked.length) return;
    setBusy(rows);
    setSteps({});
    setWrong("");
    const said = await api.publish(versionsOf(rows, chosen), (step) => setSteps((s) => after(s, step))).catch(() => SILENT);
    if (said.ok) {
      await refreshed().catch(() => {}); // so that what's left to review is known at once
      setWent({ rows, ticked, done: said.done });
      setChosen(NONE);
    } else setWrong(said.said);
    setBusy(null);
  };
  const name = !of ? game?.name : (game?.objects.find((o) => `object:${o.id}` === of)?.name ?? scenes.find((s) => s.id === of)?.scene.name);
  return (
    <dialog
      ref={dialog}
      className={`review${went ? " went" : ""}`}
      aria-labelledby="reviewing"
      onCancel={(e) => busy && e.preventDefault()}
      onClose={() => set({ asking: null })}
    >
      {went ? (
        <Published went={went} more={now.length > 0} again={() => setWent(null)} close={close} change={(done) => setWent({ ...went, done })} />
      ) : (
        <form onSubmit={(e) => void publish(e)}>
          <header>
            <h2 id="reviewing">Review {name}</h2>
            <span className="soft">Compare what your project has now with what it will get</span>
            <button type="button" className="tool square" aria-label="Close" data-tip="Close" disabled={!!busy} onClick={close}>
              <Line name="close" />
            </button>
          </header>
          <Rows rows={rows} chosen={chosen} choose={setChosen} steps={busy && steps} />
          <footer>
            {wrong ? <pre role="alert">{wrong}</pre> : busy ? <Going ticked={ticked} steps={steps} /> : <span>{footOf(rows, chosen)}</span>}
            <button type="button" className="do" disabled={!!busy} onClick={close}>
              Cancel
            </button>
            <PublishButton n={ticked.length} busy={!!busy} />
          </footer>
        </form>
      )}
    </dialog>
  );
}

const PublishButton = ({ n, busy }: { n: number; busy: boolean }) => (
  <button type="submit" className="do goes" disabled={!n || busy} aria-label={busy ? undefined : `Publish ${n}`}>
    {busy ? "Publishing…" : "Publish"}
    {n > 0 && <Badge n={n} />}
  </button>
);

function Going({ ticked, steps }: { ticked: Row[]; steps: Steps }) {
  const { says, past } = goingOf(ticked, steps);
  return (
    <div className="going">
      <span role="status">{says}</span>
      <progress aria-label="Published" max={ticked.length} value={past} />
    </div>
  );
}

/* `steps` is there while they're published, and nothing can be changed then. */
type RowsProps = { rows: Row[]; chosen: Chosen; choose: (chosen: Chosen) => void; steps: Steps | null };

function Rows({ rows, chosen, choose, steps }: RowsProps) {
  const several = new Set(rows.map((r) => r.object)).size > 1;
  return (
    <div className="rows">
      <fieldset disabled={!!steps}>
        {!rows.length && <p className="none-left">There's nothing left to review.</p>}
        {rows.map((row, n) => (
          <div key={row.asset.id}>
            {several && row.object !== rows[n - 1]?.object && (
              <h3>
                <Icon of="object" size={18} />
                {row.object.name}
              </h3>
            )}
            <Change row={row} chosen={chosen} choose={choose} step={steps?.[row.asset.id]} />
          </div>
        ))}
      </fieldset>
    </div>
  );
}

const STEPS = {
  doing: <span role="img" aria-label="Publishing it" className="spin" />,
  done: (
    <span role="img" aria-label="Published" className="is-done">
      <Line name="check" size={22} />
    </span>
  ),
  failed: (
    <span role="img" aria-label="It couldn't be published" className="is-failed">
      !
    </span>
  ),
};

function Change({ row, chosen, choose, step }: { row: Row; step?: Steps[string] } & Pick<RowsProps, "chosen" | "choose">) {
  const { asset, had, versions, known } = row;
  const { id } = asset;
  const can = canTick(row, chosen);
  const on = isTicked(row, chosen);
  const open = versions.length > 1 && !can;
  const about = open ? `${versions.length} versions. Pick the one you want` : row.about || (known ? "" : "In no doc yet. Publishing it writes it in.");
  return (
    <div className="review-row">
      <label className="what-of">
        {step ? (
          STEPS[step]
        ) : (
          <input
            type="checkbox"
            aria-label={`Publish ${asset.name}`}
            checked={on}
            disabled={!can}
            onChange={() => choose({ ...chosen, on: { ...chosen.on, [id]: !on } })}
          />
        )}
        <span>
          <b>
            <Icon of={asset.type} size={19} />
            {asset.name}
          </b>
          <small className={open ? "warn" : ""}>{about}</small>
        </span>
      </label>
      {had ? <Side entry={had} beside={versions[0]} title="Published" /> : <div className="pane fresh">Not in your project yet</div>}
      {versions.length > 1 ? (
        <div role="radiogroup" aria-label={`Version of ${asset.name}`} className="pane new versions-of">
          {versions.map((e) => (
            <OneVersion
              key={e.id}
              entry={e}
              on={chosen.version[id] === e.id}
              pick={() => choose({ on: { ...chosen.on, [id]: true }, version: { ...chosen.version, [id]: e.id } })}
            />
          ))}
        </div>
      ) : versions[0] ? (
        <Side entry={versions[0]} beside={had} title="New" />
      ) : (
        <div className="pane new fresh">There's nothing to look at of this one</div>
      )}
    </div>
  );
}

const ms = (entry: Entry) => entry.item.picture!.steps.reduce((sum, [, lasts]) => sum + lasts, 0);

function Side({ entry, beside, title }: { entry: Entry; beside?: Entry | null; title: string }) {
  const { picture, sound } = entry.item;
  return (
    <div className={`pane${title === "New" ? " new" : ""}${sound ? " loud" : ""}`}>
      <div className="about-it">
        <b>{title}</b>
        {picture && (
          <small>
            {picture.steps.length > 1 ? (
              <>
                {picture.steps.length} frames
                <br />
                {clock(ms(entry))}
              </>
            ) : (
              `${picture.w} × ${picture.h}`
            )}
          </small>
        )}
      </div>
      {picture ? <Shown entry={entry} beside={beside?.item.picture ? beside : entry} /> : <Heard entry={entry} name={title.toLowerCase()} />}
    </div>
  );
}

const ROOM = { w: 264, h: 134 }; // as in review.css

/* It moves as it does in the game, without the empty room around it, and as large as the one beside it, so that a change in size is seen. */
function Shown({ entry, beside }: { entry: Entry; beside: Entry }) {
  const area = useUsed(useMemo(() => trackOf(entry), [entry]));
  const other = useUsed(useMemo(() => trackOf(beside), [beside]));
  if (!area || !other) return <div className="shown" />;
  const fits = Math.min(ROOM.w / Math.max(area.w, other.w), ROOM.h / Math.max(area.h, other.h));
  const k = fits > 1 ? Math.min(4, Math.floor(fits)) : fits;
  const { w, h } = entry.item.picture!;
  return (
    <div className="shown">
      <div style={{ width: area.w * k, height: area.h * k }}>
        <div style={{ left: -area.x * k, top: -area.y * k, width: w * k, height: h * k }}>
          <Frames entry={entry} />
        </div>
      </div>
    </div>
  );
}

function Heard({ entry, name }: { entry: Entry; name: string }) {
  const playing = useCanvas((s) => s.playing === entry.id);
  const { seconds } = entry.item.sound!;
  return (
    <div className="hear" style={{ "--color": KINDS[entry.asset.type].color } as CSSProperties}>
      <button type="button" className="tool round on" aria-label={`${playing ? "Stop" : "Play"} ${entry.asset.name}, ${name}`} onClick={() => play(entry)}>
        <Line name={playing ? "pause" : "play"} size={18} />
      </button>
      <span className="heard">
        <Wave entry={entry} />
        {playing && <span className="head" style={{ animationDuration: `${seconds}s` }} />}
      </span>
      <small>{clock(seconds * 1000)}</small>
    </div>
  );
}

function OneVersion({ entry, on, pick }: { entry: Entry; on: boolean; pick: () => void }) {
  const { item, asset } = entry;
  // A sound's play button is beside the label, since a click on it isn't a pick.
  return (
    <div className={`one-of${item.sound ? " loud" : ""}${on ? " on" : ""}`}>
      <label>
        <input type="radio" name={asset.id} checked={on} onChange={pick} />
        {item.picture && <Look thing={entry} size={84} live />}
        <span className="name" data-tip={item.name}>
          {item.name.replace(`${asset.name}-`, "")}
        </span>
      </label>
      {item.sound && <Heard entry={entry} name={item.name} />}
    </div>
  );
}

type PublishedProps = { went: Went; more: boolean; again: () => void; close: () => void; change: (done: api.Done[]) => void };

function Published({ went: { rows, ticked, done }, more, again, close, change }: PublishedProps) {
  const left = leftOf(rows, done);
  const said = new Map(done.map((d) => [d.asset, d]));
  const good = ticked.filter((r) => said.get(r.asset.id)?.ok);
  const later = rows.filter((r) => !ticked.includes(r)).map((r) => r.asset.name);
  const goes = (r: Row) => {
    const { to } = said.get(r.asset.id)!;
    return to.length ? to.join(", ") : r.had ? "Your project doesn't have this one yet" : "Your project doesn't have it yet";
  };
  return (
    <div className="after">
      <header>
        {good.length > 0 && <Line name="check" size={24} />}
        <h2 id="reviewing">
          {good.length ? `Published ${good.length}` : done.some((d) => d.unsure) ? "It stopped before it was over" : "Nothing was published"}
        </h2>
      </header>
      <div className="all-of-it">
        <ul className="gone-to">
          {good.map((r) => (
            <li key={r.asset.id}>
              <Icon of={r.asset.type} size={18} />
              <b>{r.asset.name}</b>
              <span>{goes(r)}</span>
            </li>
          ))}
        </ul>
        {left.length > 0 && <h3>{left.length > 1 ? `${left.length} things are left` : "One thing is left"}</h3>}
        {left.map((one) => (
          <ToDo key={one.title} {...one} replaced={(now) => change(done.map((d) => (d.asset === now.asset ? now : d)))} />
        ))}
        {later.length > 0 && <p className="soft">Still to publish: {list(later)}.</p>}
      </div>
      <footer>
        {more && (
          <button type="button" className="do" onClick={again}>
            Back to the review
          </button>
        )}
        <button type="button" className="do yes" onClick={close}>
          Done
        </button>
      </footer>
    </div>
  );
}

function ToDo({ title, says, path, replace, replaced }: Left & { replaced: (now: api.Done) => void }) {
  const [working, setWorking] = useState(false);
  const [wrong, setWrong] = useState("");
  const go = async () => {
    setWorking(true);
    setWrong("");
    const said = await api.replace(replace!).catch(() => SILENT);
    setWorking(false);
    if (said.ok) replaced({ ...said, asset: replace! });
    else setWrong(said.said);
  };
  return (
    <div className="to-do">
      <div>
        <b>{title}</b>
        <p>{says}</p>
        {path && <p className="path">{path}</p>}
        {wrong && <pre role="alert">{wrong}</pre>}
      </div>
      {replace && (
        <button type="button" className="do" disabled={working} onClick={() => void go()}>
          {working ? "Replacing…" : "Replace it"}
        </button>
      )}
    </div>
  );
}
