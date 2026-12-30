import { between, breathe } from "../code/time.js";

const WINDOWS = [
  [1.0, 0.6, 0.27],
  [1.0, 0.7, 0.38],
  [-5, 26, 0.6],
];

export const scene = {
  title: "Still Pond",
  words: "Someone left the lights on for you.",
  date: "An example",
  alt: "A small wooden house on stilts at the edge of a pond at night. Lanterns hang in a red maple, a cat sits on the jetty, and a boat passes now and then.",
  keep: 0.45,
  look: { focus: { soft: 0.2 } },
  stops: [
    [0.3, 0.6, 2.0],
    [-4.7, -8.3, 0.5],
    [4.6, 3.6, 5.6],
    [-3.3, -4.7, 1.0],
    [-5, 26, 0.6],
  ],
  visitor: {
    path: [
      [30, 1, 0],
      [17, -4, 0],
      [9, -5.5, 0],
      [3, -5.9, 0],
      [-3.4, -6.8, 0],
      [-12, -6, 0],
      [-22, -1, 0],
      [-32, 6, 0],
    ],
    first: 16,
    rest: 50,
    speed: 1.2,
    length: 2.7,
    tall: 1.3,
    wide: 0.5,
    parts: [{ part: "boat", back: 1.35, reach: 0.8, rock: 0.035, body: true }],
    lamp: { back: 0.05, height: 0.98, color: [1.5, 0.7, 0.2], spill: 1.2, beam: false },
  },
  turning: [],
  bulbs: {
    lantern: { level: 1, pace: 0.8, depth: 0.3 },
    fireflies: { level: 1.2, pace: 1.3, depth: 0.92 },
    far: { level: 1.7, pace: 0.42, depth: 0.5 },
  },
  plates(time) {
    return {
      moon: breathe([1, 1, 1], time, 37, 0.1, 0.12),
      front: [1, 1, 1],
      sky: breathe([1, 1, 1], time, 41, 0.4, 0.06),
      house: breathe(between(WINDOWS, time, 40), time, 5.3, 0.2, 0.07),
      lantern: breathe([1, 0.98, 0.95], time, 7.1, 0.6, 0.14),
      fireflies: breathe([1, 1, 1], time, 9, 0.3, 0.3),
      far: breathe([1.4, 1.2, 1], time, 23, 0.5, 0.2),
    };
  },
  homes: {
    reeds: [-7.6, -8.6, 0.8],
    jetty: [-3.3, -4.7, 0.6],
    house: [0.3, 1, 1.8],
    tree: [4.7, 4.2, 4],
  },
  sound: {
    air: "wind",
    deep: "hum",
    glow: "chord",
    far: "wash",
    near: "paddle",
    details: [
      ["drop", "jetty"],
      ["drop", "reeds"],
      ["knock", "jetty"],
      ["cricket", "reeds"],
      ["cricket", "tree"],
      ["rustle", "tree"],
    ],
    gap: [6, 11, 34],
    levels: { air: 0.23, deep: 0.17, glow: 0.14, far: 0.3, near: 0.5, detail: 0.5, echo: 0.5 },
  },
};
