const USUAL = {
  lens: { strength: 0.039, limit: 0.024, calm: 0.014 },
  focus: { pull: 1.9, hold: 12, linger: 3, visit: 14, dream: 0.9, soft: 0 },
  sway: { rise: 0.5, ease: 1.7 },
  edge: { round: 0.012, soft: 0.0016 },
  opening: 3,
  widest: 1800,
  widestLight: 1300,
};

const joined = (usual, own) => {
  const flat = Array.isArray(usual) || typeof usual !== "object" || typeof own !== "object";
  return flat ? own : { ...usual, ...own };
};

export function treatmentOf(hour, look = {}) {
  const all = { ...USUAL, ...hour };
  const own = Object.entries(look).filter(([key]) => key in all);
  return { ...all, ...Object.fromEntries(own.map(([key, value]) => [key, joined(all[key], value)])) };
}

export function dress({ page }, shape) {
  const root = document.documentElement.style;
  for (const [name, value] of Object.entries(page)) root.setProperty(`--${name}`, value);
  root.setProperty("--shape", shape);
  document.documentElement.classList.toggle("wide", shape > 1.15);
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", page.paper);
}
