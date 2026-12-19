/* What `assetcraft canvas` sends. See assetcraft/canvas/game.py. */
export type AssetType = "sprite" | "animation" | "effect" | "backdrop" | "ui" | "sfx" | "music" | "voice";
export type Status = "to make" | "draft" | "accepted";

/* A sheet at its true size: a frame of w by h, in so many columns and rows. Each step is a frame and how many ms it's shown. A still one has none. */
export type Picture = { w: number; h: number; cols: number; rows: number; steps: [number, number][] };
export type Sound = { seconds: number; wave: number[] };

/* One file of an asset: the accepted one, or a version that's being tried. */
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
};

export type Asset = {
  id: string;
  object: string;
  name: string;
  type: AssetType;
  status: Status;
  working: boolean;
  description: string;
  items: Item[];
  to: string | null;
  inGame: boolean;
};

export type GameObject = { id: string; name: string; collection: string | null; groups: string[]; palette: string[] };
export type Game = {
  name: string;
  stamp: string;
  collections: { id: string; name: string }[];
  groups: { id: string; name: string; kind: string }[];
  objects: GameObject[];
  assets: Asset[];
  wrong: number;
};

/* An item with what it belongs to, and the room it takes in the game's own pixels. */
export type Entry = { id: string; item: Item; asset: Asset; object: GameObject; w: number; h: number };
