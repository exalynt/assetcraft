/* What `assetcraft canvas` sends. See assetcraft/canvas/game.py. */
export type AssetType = "sprite" | "animation" | "effect" | "backdrop" | "ui" | "sfx" | "music" | "voice";
export type Status = "not published" | "draft" | "published";

/* A sheet at its true size: a frame of w by h, in so many columns and rows. Each step is a frame and how many ms it's shown. A still one has none. */
export type Picture = { w: number; h: number; cols: number; rows: number; steps: [number, number][]; loop?: boolean };
export type Sound = { seconds: number; wave: number[] };

/* One file of an asset: the published one, or a version that's being tried. */
export type Item = {
  id: string;
  name: string;
  file: string;
  stamp: string;
  draft: boolean;
  picture?: Picture;
  sound?: Sound;
  colors: string[];
  off: string[];
  /* An overlay's: the animation that it's on. */
  on?: string;
};

export type Asset = {
  id: string;
  object: string;
  name: string;
  type: AssetType;
  /* What made it, which an overlay and a sequence can only be told apart by. Null when there's nothing of it yet. */
  kind: string | null;
  status: Status;
  /* Whether its object's doc has it. */
  listed: boolean;
  hasDrafts: boolean;
  /* The moments that its doc names. */
  cues: string[];
  description: string;
  items: Item[];
  to: string | null;
  inGame: boolean;
  /* The assets that its doc says it goes with, and those it's made from, as <object>/<asset>. */
  with: string[];
  from: string[];
  /* Only an overlay without art has these: where its spot is. Nothing can wear one. */
  points?: unknown;
};

export type GameObject = { id: string; name: string; collection: string | null; groups: string[]; palette: string[] };
export type Game = {
  name: string;
  stamp: string;
  collections: { id: string; name: string }[];
  groups: { id: string; name: string; kind: string }[];
  objects: GameObject[];
  assets: Asset[];
  states: State[];
  scenes: Scene[];
  wrong: number;
};

/*
 * One picture or sheet in a scene, with all that's needed to show it at any moment, in ms. assetcraft/scenes/timeline.py works them out, and says what
 * each of these is. `owner` is the object in the scene that it belongs to, and is null for what comes on by itself.
 */
export type Track = {
  owner: string | null;
  object: string;
  asset: string;
  file?: string;
  stamp?: string;
  todo?: string;
  w: number;
  h: number;
  cols: number;
  steps: [number, number][];
  at: number;
  until: number | null;
  from: number;
  every: number | null;
  hold: boolean;
  flip: boolean;
  points: [number, number, number][];
  round?: number;
};
export type Heard = { object: string; asset: string; name: string; file: string; stamp: string; at: number; until: number; loop: boolean; volume: number };
export type Placed = {
  key: string;
  object: string;
  shows: string;
  state: string | null;
  at: [number, number];
  flip: boolean;
  wears: Record<string, number>;
  sound: boolean;
};
export type Script = { length: number; steps: number[]; says: [number, string][]; sounds: Heard[]; tracks: Track[] };

/* A scene worked out. When something in its doc is wrong, there can be only that. */
export type Played = {
  wrong: string[];
  notes: string[];
  size?: [number, number];
  repeat?: boolean;
  objects?: Placed[];
  still?: Track[];
  script?: Script;
};
export type Mode = "newest" | "published";
/* What names a scene or a state anywhere, such as scene:pond or object:toad#hopping. Its `id` is only a part of that, and finds nothing. */
export type Ref = `scene:${string}` | `object:${string}`;
/* `ref` is its name. `uses` is every object it shows anything of, also those that only come on in its script. */
export type Scene = { ref: Ref; id: string; name: string; description: string; collection: string | null; uses: string[] } & Record<Mode, Played>;
/* One of the ways that an object's assets are put together, played by itself just as a scene is. `short` is its name without its object's. */
export type State = Scene & { object: string; short: string; pieces: ({ shows: string } & Record<string, unknown>)[] };
/* What's tried of an object in place of what the scene's doc says. Only where it stands can be saved. */
export type Tried = { at?: [number, number]; shows?: string; wears?: Record<string, number>; flip?: boolean };

/* An item with what it belongs to, and the room it takes in the game's own pixels. */
export type Entry = { id: string; item: Item; asset: Asset; object: GameObject; w: number; h: number };
/* A scene or a state on the canvas, by its reference, and whether anything in it has drafts, or is published. */
export type Stood = { id: Ref; scene: Scene | State; w: number; h: number; hasDrafts: boolean; published: boolean };
/* What an object looks like by itself: one of its states, one of its assets, or a few of those when none says what it looks like. */
export type Lead = Stood | Entry | Entry[];
/* An object as one thing, by its reference, such as object:toad. */
export type Whole = { id: string; object: GameObject; lead: Record<Mode, Lead>; w: number; h: number; hasDrafts: boolean; published: boolean };
/* Everything that can be put on the canvas. */
export type Thing = Entry | Stood | Whole;
