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
  /* A draft's, when it's one of several versions to choose from: what it's called, as the agent and the commands call it too, and what the
  version it was made from is called, if that's still there. */
  label?: string;
  from?: string;
  picture?: Picture;
  sound?: Sound;
  colors: string[];
  off: string[];
  /* An overlay's: the animation that it's on. */
  on?: string;
  /* What its doc calls each frame that's shown, which is what a cue is, and when each cue comes, in ms. */
  numbers?: number[];
  cues?: Record<string, number>;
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
  /* The number of the frame that its doc has each on. */
  moments: Record<string, number>;
  /* How loud a sound is in the sound balance, from 0 to 1. */
  volume: number;
  /* Whether it's drawn as light, which is added to what's behind it. */
  light?: boolean;
  /* The place in its own frame that it turns around, when its doc says one. */
  pivot?: [number, number];
  description: string;
  items: Item[];
  /* Where the project's copy goes when it's published, without its ending. Null when the docs don't say. */
  to: string | null;
  /* The assets that its doc says it goes with, and those it's made from, as <object>/<asset>. */
  with: string[];
  from: string[];
  /* Only an overlay without art has these: where its spot is. Nothing can wear one. */
  points?: unknown;
};

/* `doc` is whether it has one: one that something was only made for has none yet. */
export type GameObject = { id: string; name: string; description: string; doc: boolean; collections: string[]; palette: string[] };
export type Game = {
  name: string;
  stamp: string;
  collections: { id: string; name: string }[];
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
export type Ease = "in" | "out" | "both";
type Sways = { by?: [number, number]; turn?: number; ms: number; after?: number };
export type Move = {
  sway?: Required<Sways>;
  /* When each starts, for how long, from how many degrees to how many, and its ease. */
  turns?: [number, number, number, number, Ease | null][];
  around?: [number, number, number][];
  /* The same, from one place to another. */
  view?: [number, number, number, number, number, number, Ease | null][];
};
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
  /* The ID of the state whose first piece it is. One of the others has its key in `piece`. */
  state?: string;
  piece?: string;
  round?: number;
  light?: boolean;
  repeats?: [number, number];
  moves?: Move[];
  /* For what a step adds: which step, and which of what it adds, from 0. */
  part?: [number, number];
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
  turn?: number;
  scroll?: number;
  repeats?: boolean;
};
export type Script = { length: number; steps: number[]; parts?: StepPlayed[]; says: [number, string][]; sounds: Heard[]; tracks: Track[]; view?: Move["view"] };
/*
 * When a step starts, when the next one does, and when everything in it comes on and for how long. `n` is which of the things that this one does in the
 * step it is, and `cues` when each cue of what it plays comes, from its start. What's added and stays has no `ms`.
 */
export type StepPlayed = {
  at: number;
  ends: number;
  acts: { who: string; n: number; at: number; ms: number; cues: Record<string, number> }[];
  adds: { at: number; ms: number | null }[];
};

/* What a scene's doc says, as it's written. See docs/format.md. */
export type SaidPlaced = {
  shows: string;
  id?: string;
  at?: [number, number];
  flip?: boolean;
  wears?: Record<string, number>;
  size?: [number, number];
  volume?: number;
  turn?: number;
  /* How much it moves when the view does. Without it, 1. */
  scroll?: number;
  repeats?: boolean;
};
/* One thing that an object does in a step. */
export type SaidAct = {
  play?: string;
  to?: [number, number];
  at?: [number, number];
  ms?: number;
  ease?: Ease;
  after?: number | string;
  flip?: boolean;
  turn?: number;
  wears?: Record<string, number>;
  stay?: boolean;
};
/* What a step brings on by itself. */
export type SaidAdded = {
  shows: string;
  at?: [number, number];
  to?: [number, number];
  follows?: string;
  behind?: string;
  after?: number | string;
  ms?: number;
  ease?: Ease;
  flip?: boolean;
  turn?: number;
  stay?: boolean;
  volume?: number;
  scroll?: number;
};
/* `wait`, `add` and `view`, which is where the picture looks, and else what each object does, by what the script calls it. */
export type SaidStep = { wait?: number; add?: SaidAdded | SaidAdded[] } & Record<string, unknown>;
export type SceneDoc = { size: [number, number]; repeat?: boolean; objects: SaidPlaced[]; script?: SaidStep[] };

/*
 * One of a state's pieces. The first leads, and only it has `starts`, `numbers`, `cues` and `loop`: when each of its frames starts, what its doc calls each, which
 * is what a cue is, and when each cue comes. The others have a `place` in the first one's own frame, unless they're only heard. `ms` is null for what goes on and on.
 */
export type Piece = {
  key: string;
  shows: string;
  asset: string;
  sound: boolean;
  comes: number;
  ms: number | null;
  after?: number | string;
  follows?: string;
  /* How far it is from the spot that it follows. */
  offset?: [number, number];
  /* From the corner of its picture to the pixel that its place is of. For the first one, it's to where the others' places are counted from. */
  by?: [number, number];
  volume?: number;
  behind?: boolean;
  flip?: boolean;
  turn?: number;
  sways?: Sways;
  /* Whether its doc says for how long it's there, which is `ms` then. */
  cut?: boolean;
  place?: [number, number] | null;
  file?: string;
  draft?: boolean;
  starts?: number[];
  numbers?: number[];
  cues?: Record<string, number>;
  loop?: boolean;
};

/* A scene worked out. When something in its doc is wrong, there can be only that. */
export type Played = {
  wrong: string[];
  notes: string[];
  size?: [number, number];
  repeat?: boolean;
  objects?: Placed[];
  still?: Track[];
  script?: Script;
  /* The assets that are only a spot, by their IDs, which something in it follows. */
  spots?: string[];
  /* Only a state has these. */
  pieces?: Piece[];
};
/* What names a scene or a state anywhere, such as scene:pond or object:toad#hopping. Its `id` is only a part of that, and finds nothing. */
export type Ref = `scene:${string}` | `object:${string}`;
/*
 * `ref` is its name. `uses` is every object it shows anything of, also those that only come on in its script. Only a scene has its `doc`, and it's null when
 * something in it isn't right. `newest` is how it plays, with the newest drafts.
 */
export type Scene = { ref: Ref; id: string; name: string; description: string; uses: string[]; doc?: SceneDoc | null; newest: Played };
/* One of the ways that an object's assets are put together, played by itself just as a scene is. `short` is its name without its object's. */
export type State = Scene & { object: string; short: string; pieces: ({ shows: string } & Record<string, unknown>)[] };
/*
 * What's tried of an object in place of what the scene's doc says, or of one of a state's pieces, by its key. All of a piece can be saved, and of an object only
 * where it stands. Null takes a setting out. A cue is the number of a frame.
 */
export type Tried = PieceTried & { shows?: string; wears?: Record<string, number> };

export type PieceTried = {
  at?: [number, number] | null;
  /* For one that follows a spot, in place of `at`. */
  offset?: [number, number] | null;
  follows?: string | null;
  after?: number | string | null;
  ms?: number | null;
  flip?: boolean | null;
  volume?: number | null;
  behind?: boolean | null;
  turn?: number | null;
  /* One of its settings that's null is taken out. */
  sways?: { [K in keyof Sways]?: Sways[K] | null } | null;
  cues?: Record<string, number>;
};

/* An item with what it belongs to, and the room it takes in the game's own pixels. */
export type Entry = { id: string; item: Item; asset: Asset; object: GameObject; w: number; h: number };
/* A scene or a state on the canvas, by its reference, and whether anything in it has drafts, or is published. */
export type Stood = { id: Ref; scene: Scene | State; hasDrafts: boolean; published: boolean } & Art;
/* `art` is how large its picture is, in the box that `w` and `h` are of. */
export type Art = { w: number; h: number; art: { w: number; h: number } };
/* What an object looks like by itself: one of its states, one of its assets, or a few of those when none says what it looks like. */
export type Lead = Stood | Entry | Entry[];
/* An object as one thing, by its reference, such as object:toad. A set only keeps assets together that belong to nothing, such as the music. */
export type Whole = { id: string; object: GameObject; set: boolean; lead: Lead; hasDrafts: boolean; published: boolean } & Art;
/* Everything that can be put on the canvas. */
export type Thing = Entry | Stood | Whole;
