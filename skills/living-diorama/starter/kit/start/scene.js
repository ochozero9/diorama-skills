import { breathe } from "../code/time.js";

export const scene = {
  title: "Untitled",
  words: "",
  date: "",
  alt: "Describe the place in one sentence for people who cannot see it.",
  keep: 0.5,
  look: {},
  stops: [
    [0, 0, 1.4],
    [-2.5, -9, 0.6],
    [0, 55, 3],
  ],
  visitor: null,
  turning: [],
  bulbs: {},
  plates(time) {
    return {
      sun: [1, 1, 1],
      sky: breathe([1, 1, 1], time, 29, 0.2, 0.06),
      fill: [1, 1, 1],
    };
  },
  homes: {
    main: [0, 1, 1.5],
    grass: [-3, -9, 0.5],
  },
  sound: {
    air: "wind",
    details: [["rustle", "grass"]],
    gap: [8, 12, 40],
    levels: { air: 0.3, deep: 0.17, glow: 0.14, far: 0.3, near: 0.5, detail: 0.5, echo: 0.4 },
  },
};
