import type { Kind as What } from "./layout.ts";
import type { Asset, AssetType } from "./types.ts";

type Kind = { name: string; one: string; color: string; d: string; stroke?: number };

/* What there is to say when there's nothing of an asset here: git leaves drafts out, so somebody else can have some. */
export const NOTHING = "Not published, and there are no drafts on this computer. Someone else may have some";

/* What an asset is, but for one that's published and has no newer drafts: that's what most are. */
export function aboutOf(asset: Asset): string {
  const drafts = asset.items.filter((i) => i.draft).length;
  if (!drafts) return asset.status === "published" ? "" : asset.status;
  const newer = asset.status === "published" ? "newer " : "";
  return drafts > 1 ? `${drafts} ${newer}drafts` : `${newer}draft`;
}

/* The types assetcraft makes. With the collections and objects a game has, they're all the canvas goes by. */
export const KINDS: Record<AssetType, Kind> = {
  sprite: {
    ...{ name: "Sprites", one: "Sprite", color: "#e3e8ef", stroke: 3.2 },
    d: "M16.6 5.4h6.8v7h-6.8zM13.2 15.6h13.6v9.8H13.2zM7.7 16.8v7.6M32.8 16.8v7.6M16.6 27v7.4M23.4 27v7.4",
  },
  animation: {
    ...{ name: "Animations", one: "Animation", color: "#7aa6f3" },
    d: "M6 6h28a1 1 0 0 1 1 1v26a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zM15 9v22h10V9zM8 9v4h4V9zM8 16v2.6h4V16zM8 21.6v2.6h4v-2.6zM8 27v4h4v-4zM28 9v4h4V9zM28 16v2.6h4V16zM28 21.6v2.6h4v-2.6zM28 27v4h4v-4z",
  },
  effect: {
    ...{ name: "Effects", one: "Effect", color: "#e2a13c", stroke: 3.4 },
    d: "M20 5.7v6.6M20 27.7v7.6M5.7 20h6.6M27.8 20h6.6M9.8 9.8l4.2 4.2M30.2 9.8L26 14M9.8 30.8L14 26.2M30.2 30.8L26 26.2",
  },
  backdrop: {
    ...{ name: "Backdrops", one: "Backdrop", color: "#75d0c0", stroke: 3.3 },
    d: "M25.6 11a3.4 3.4 0 1 0 6.8 0a3.4 3.4 0 1 0-6.8 0zM5.8 33.2L14.4 18.8L21 28L25.7 22.2L35.4 33.2z",
  },
  ui: {
    ...{ name: "UI", one: "UI", color: "#a490f3", stroke: 3.3 },
    d: "M22 24.4H5.3V9.7H30V20M11 17.2h11M24.6 22.4L34.6 26.2L30 28.5L28.2 34z",
  },
  sfx: {
    ...{ name: "SFX", one: "Sound effect", color: "#de7cb3", stroke: 3.5 },
    d: "M5.5 20H10L13.2 9.8L18.9 30L23.2 15.5L26.6 24.5H34.4",
  },
  music: {
    ...{ name: "Music", one: "Music", color: "#b3e259", stroke: 3.5 },
    d: "M6.3 28.8a4.7 4.7 0 1 0 9.4 0a4.7 4.7 0 1 0-9.4 0zM24.7 25.6a4.7 4.7 0 1 0 9.4 0a4.7 4.7 0 1 0-9.4 0zM15.7 28.8V10L34.1 6.3V25.6",
  },
  voice: {
    ...{ name: "Voice", one: "Voice line", color: "#e37b87", stroke: 3.3 },
    d: "M15.6 9.9a4.4 4.4 0 0 1 8.8 0v8.7a4.4 4.4 0 0 1-8.8 0zM9.9 17.8C9.9 24 14.4 28.3 20 28.3S30.1 24 30.1 17.8M20 28.3v6M14.6 34.5h10.8",
  },
};

export const NAMES = Object.fromEntries(Object.entries(KINDS).map(([k, v]) => [k, v.name])) as Record<AssetType, string>;

export function KindIcon({ type, size }: { type: AssetType; size: number }) {
  const { d, color, stroke } = KINDS[type];
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 40 40" className="icon">
      <path
        d={d}
        fill={stroke ? "none" : color}
        stroke={stroke ? color : "none"}
        strokeWidth={stroke}
        fillRule="evenodd"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

const LINES = {
  foldAll: "M6 3.5L10 7.5L14 3.5M6 16.5L10 12.5L14 16.5",
  search: "M8.8 3.2a5.6 5.6 0 1 0 0 11.2a5.6 5.6 0 1 0 0-11.2zM13 13l4 4",
  undo: "M7 4L3.5 7.5L7 11M3.5 7.5H12a4.2 4.2 0 0 1 0 8.4H8",
  flag: "M5 17V3.5h10l-2.5 3.5l2.5 3.5H5",
  behind: "M3 3h9v9H3zM15 8h2v9H8v-2",
  turn: "M7.5 5.5l4.5 4.5l-4.5 4.5",
  check: "M4.5 10.5l3.6 3.6L15.5 6.4",
  close: "M5.5 5.5l9 9M14.5 5.5l-9 9",
  on: "M6.3 10.3l2.5 2.5l5-5.4",
  add: "M10 6.6v6.8M6.6 10h6.8",
  remove: "M6.6 10h6.8",
  minus: "M5 10h10",
  plus: "M10 5v10M5 10h10",
  asset: "M3 3.5h5.5V9H3zM11.5 3.5H17V9h-5.5zM3 11.5h5.5V17H3zM11.5 11.5H17V17h-5.5z",
  object: "M10 2.8l6.3 3.6v7.2L10 17.2l-6.3-3.6V6.4zM3.7 6.4L10 10l6.3-3.6M10 10v7.2",
  scene: "M3 4h14v12H3zM8.2 7.2v5.6l4.6-2.8z",
  state: "M10 3l7 3.6l-7 3.6l-7-3.6zM3 10l7 3.6l7-3.6M3 13.4l7 3.6l7-3.6",
  drafts: "M4 16l.8-3.4L13.4 4l2.6 2.6l-8.6 8.6zM11.6 5.8l2.6 2.6",
  collection: "M3.5 3.5h5.2l7.8 7.8l-5.2 5.2l-7.8-7.8zM6.6 6.6h.1",
  group: "M3 5h5l1.6 2H17v8.5H3z",
  all: "M4 5h12M4 10h12M4 15h12",
  back: "M11.5 5.5L7 10l4.5 4.5",
  play: "M6.5 4.5v11l8.5-5.5z",
  frameBack: "M11 5L4.5 10L11 15zM15 5v10",
  frameOn: "M9 5l6.5 5L9 15zM5 5v10",
  earlier: "M16 10H4.5M9 5.5L4.5 10L9 14.5",
  later: "M4 10h11.5M11 5.5l4.5 4.5l-4.5 4.5",
  grid: "M3 3h14v14H3zM3 7.7h14M3 12.3h14M7.7 3v14M12.3 3v14",
  pause: "M7 5v10M13 5v10",
  stop: "M5 5v10M15 5L8.5 10L15 15z",
  heard: "M3.5 8v4h2.8L10 15V5L6.3 8zM12.8 7.5a3.6 3.6 0 0 1 0 5M15 5.4a6.6 6.6 0 0 1 0 9.2",
  muted: "M3.5 8v4h2.8L10 15V5L6.3 8zM13 8l4 4M17 8l-4 4",
  goto: "M8 5H4.5v10.5H15V12M11 4.5h4.5V9M15.2 4.8L9.5 10.5",
  wait: "M10 3.2a6.8 6.8 0 1 0 0 13.6a6.8 6.8 0 1 0 0-13.6zM10 6.2V10l2.6 1.8",
  spot: "M10 2.8v3.4M10 13.8v3.4M2.8 10h3.4M13.8 10h3.4M10 6.4a3.6 3.6 0 1 0 0 7.2a3.6 3.6 0 1 0 0-7.2z",
  down: "M5.5 7.8L10 12.3l4.5-4.5",
  grip: "M7.5 5v.1M7.5 10v.1M7.5 15v.1M12.5 5v.1M12.5 10v.1M12.5 15v.1",
  copy: "M7 7h9.5v9.5H7zM13 7V3.5H3.5V13H7",
  trash: "M4 5.5h12M8 5.5V3.5h4v2M5.5 5.5l.7 11h7.6l.7-11M8.4 8.5v5M11.6 8.5v5",
  pen: "M4 16l.8-3.4L13.4 4l2.6 2.6l-8.6 8.6z",
  balance: "M5 3.5v5.5M5 13v3.5M3 11h4M10 3.5v1.5M10 9v7.5M8 7h4M15 3.5v7M15 14.5v2M13 12.5h4",
  rotate: "M15.5 10a5.5 5.5 0 1 1-1.8-4.1M14 2.6v3.5h-3.5",
  sway: "M2.8 10q1.8-5 3.6 0t3.6 0t3.6 0t3.6 0",
  view: "M3 7.5V4.5h3.5M13.5 4.5H17v3M17 12.5v3h-3.5M6.5 15.5H3v-3M7.5 10h5M10.5 8l2 2l-2 2",
  repeats: "M3 5.5h14v9H3zM7.7 5.5v9M12.3 5.5v9",
  light: "M10 6.8a3.2 3.2 0 1 0 0 6.4a3.2 3.2 0 1 0 0-6.4zM10 2.4v1.9M10 15.7v1.9M2.4 10h1.9M15.7 10h1.9M4.7 4.7L6 6M14 14l1.3 1.3M15.3 4.7L14 6M6 14l-1.3 1.3",
  easeIn: "M3.5 16Q13 16 16.5 4",
  easeOut: "M3.5 16Q7 4 16.5 4",
  easeBoth: "M3.5 16C10.5 16 9.5 4 16.5 4",
  mirror: "M10 3.5v13M7.5 6v8H3zM12.5 6v8H17z",
};

export function Line({ name, size = 20 }: { name: keyof typeof LINES; size?: number }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 20 20" className="icon line">
      <path d={LINES[name]} />
    </svg>
  );
}

/* The same icon for a kind of thing wherever there's one: in the sidebar, on the canvas and in the details. */
export function Icon({ of, size }: { of: What; size: number }) {
  if (of in KINDS) return <KindIcon type={of as AssetType} size={size} />;
  const name = of as Exclude<What, AssetType>;
  return (
    <span className={`what ${name}`}>
      <Line name={name === "set" || name === "rest" ? "group" : name} size={size} />
    </span>
  );
}

const PUT: Record<Exclude<What, AssetType>, string> = {
  scene: "Scene",
  object: "Object",
  set: "Assets that belong to no object",
  rest: "Assets in no state",
  state: "State",
};

/* What one of them is called. */
export const oneOf = (of: What) => (of in KINDS ? KINDS[of as AssetType].one : PUT[of as keyof typeof PUT]);
