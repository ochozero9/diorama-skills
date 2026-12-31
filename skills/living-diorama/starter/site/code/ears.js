const limited = (v, low, high) => Math.min(high, Math.max(low, v));

export function homesOf(engine, scene) {
  const places = Object.entries(scene.homes ?? {}).map(([kind, at]) => {
    const { x, d } = engine.project(at);
    return [kind, { x: engine.across(x) * 2 - 1, far: limited((1 - d) / 0.6, 0, 1) }];
  });
  return Object.fromEntries(places);
}

export function heard({ bodies, running, progress }, look, engine) {
  const middle = bodies.length ? bodies.map((b) => engine.across(engine.project(b.at).x)).reduce((a, b) => a + b) / bodies.length : 0.5;
  return {
    focus: limited((look.depth - 0.4) / 0.6, 0, 1),
    focusX: look.across,
    visitorX: limited(middle * 2 - 1, -1, 1),
    presence: running ? Math.sin(Math.PI * progress) ** 0.8 : 0,
  };
}
