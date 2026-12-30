const within = (v) => Math.min(0.5, Math.max(-0.5, 0.5 - v));

export function createGaze(engine, scene, treatment, calm) {
  const habit = treatment.focus;
  const pointer = { x: 0.5, y: 0.5, inside: false, moved: -99, left: -99 };
  let depth = engine.project(scene.stops[0]).d;
  let speed = 0;
  let lean = [0, 0];
  let push = [0, 0];
  let across = 0;
  const floor = Math.min(...scene.stops.map((s) => engine.project(s).d)) * 0.95;

  function onVisitor({ bodies, tall }) {
    const [px, py] = engine.toPlate(pointer.x, pointer.y);
    for (const body of bodies) {
      const low = engine.project([body.at[0], body.at[1], body.at[2] - tall * 0.05]);
      const high = engine.project([body.at[0], body.at[1], body.at[2] + tall]);
      const span = low.y - high.y;
      if (Math.abs(px - low.x) < span * 0.74 && py < low.y && py > high.y) return low.d;
    }
    return 0;
  }

  function wander(time, visitor) {
    const at = time / habit.visit;
    const place = engine.project(scene.stops[Math.floor(at) % scene.stops.length]);
    const stop = { d: place.d, x: place.x * 2 - 1 };
    const lead = visitor.bodies.map((b) => engine.project(b.at)).find((p) => p.x > 0.1 && p.x < 0.9);
    if (lead) return { d: lead.d, x: lead.x * 2 - 1 };
    if (calm) return { d: engine.project(scene.stops[0]).d, x: 0 };
    return at % 1 > 1 - habit.soft ? { d: habit.dream, x: stop.x } : stop;
  }

  function goal(time, visitor) {
    const held = pointer.inside ? time - pointer.moved < habit.hold : time - pointer.left < habit.linger;
    if (!held) return wander(time, visitor);
    return { d: Math.max(floor, onVisitor(visitor) || engine.depthAt(pointer.x, pointer.y)), x: pointer.x * 2 - 1 };
  }

  function step(time, dt, visitor) {
    const want = goal(time, visitor);
    const pull = habit.pull;
    speed += (pull * pull * (want.d - depth) - 2 * pull * speed) * dt;
    depth += speed * dt;
    across += (want.x - across) * Math.min(1, dt * 0.8);
    const drift = [Math.sin(time * 0.09) * 0.22, Math.sin(time * 0.07 + 1) * 0.22];
    const aim = calm ? [0, 0] : pointer.inside ? [within(pointer.x), within(pointer.y)] : drift;
    const ease = treatment.sway.ease;
    lean = lean.map((v, i) => {
      push[i] += (ease * ease * (aim[i] - v) - 2 * ease * push[i]) * dt;
      return v + push[i] * dt;
    });
    const { side, rise } = { side: engine.meta.movement * 2, rise: treatment.sway.rise };
    return { depth, across, sway: [lean[0] * side, lean[1] * side * rise], busy: Math.abs(speed) > 0.006 || Math.hypot(...push) > 0.03 };
  }

  function watch(element, clock) {
    const place = (e) => {
      const box = element.getBoundingClientRect();
      const [right, down] = [(e.clientX - box.left) / box.width, (e.clientY - box.top) / box.height];
      const turned = box.height > box.width !== element.clientHeight > element.clientWidth;
      Object.assign(pointer, { x: turned ? down : right, y: turned ? 1 - right : down, inside: true, moved: clock() });
    };
    const leave = () => Object.assign(pointer, { inside: false, left: clock() });
    element.addEventListener("pointermove", place);
    element.addEventListener("pointerdown", place);
    element.addEventListener("pointerleave", leave);
    element.addEventListener("pointercancel", leave);
  }

  return { step, watch };
}
