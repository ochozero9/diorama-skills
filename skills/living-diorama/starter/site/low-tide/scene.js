import { breathe } from "../code/time.js";

const DECK = 0.2;
const RADIUS = 0.19;

export const scene = {
  title: "Low Tide",
  words: "Ten in the morning, nothing to do.",
  date: "An example",
  alt: "Four painted beach huts on a boardwalk between dunes and the sea on a clear morning. Bunting hangs between them, sailing boats lie on the horizon, and a small ice cream van rolls past now and then.",
  keep: 0.45,
  look: {},
  stops: [
    [-0.4, 0, 1.6],
    [-0.8, -9.1, 1.6],
    [5.4, -0.6, 0.8],
    [-9.5, 57, 2],
  ],
  visitor: {
    path: [
      [-24, -2.9, DECK],
      [-8, -2.9, DECK],
      [8, -2.9, DECK],
      [24, -2.9, DECK],
    ],
    first: 12,
    rest: 45,
    speed: 0.9,
    length: 2.3,
    tall: 1.6,
    wide: 0.5,
    parts: [
      { part: "van", back: 1.2, reach: 0.7, body: true },
      { part: "wheel", back: 0.45, lift: RADIUS, roll: RADIUS },
      { part: "wheel", back: 1.82, lift: RADIUS, side: 0.44, roll: RADIUS },
      { part: "wheel", back: 1.82, lift: RADIUS, side: -0.44, roll: RADIUS },
    ],
  },
  turning: [{ part: "spinner", at: [5.6, -0.98, 3.3], turn: 0.3, lap: 6 }],
  bulbs: {},
  plates(time) {
    const cloud = 0.16;
    return {
      sun: breathe([1, 1, 1], time, 34, 0.2, cloud),
      sky: breathe([1, 1, 1], time, 34, 0.7, 0.06),
      fill: [1, 1, 1],
    };
  },
  homes: {
    sea: [-6, 24, 0],
    grass: [-0.8, -9.1, 1.6],
    huts: [-0.4, 0, 1.6],
  },
  sound: {
    air: "wind",
    deep: "surf",
    far: "wheels",
    near: "wheels",
    details: [
      ["gull", "sea"],
      ["gull", "sea"],
      ["rustle", "grass"],
      ["knock", "huts"],
    ],
    gap: [9, 14, 45],
    levels: { air: 0.14, deep: 0.34, glow: 0, far: 0.16, near: 0.24, detail: 0.35, echo: 0.3 },
  },
};
