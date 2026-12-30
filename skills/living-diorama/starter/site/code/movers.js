const MOST = 24;
const NEAR = 4;

function moverParts(gl, meta, bytes) {
  const vertices = gl.createBuffer();
  const order = gl.createBuffer();
  const split = meta.vertices * 16;
  gl.bindVertexArray(null);
  gl.bindBuffer(gl.ARRAY_BUFFER, vertices);
  gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(bytes, 0, split), gl.STATIC_DRAW);
  const parts = {};
  let filled = false;
  for (const [name, [first, count, base]] of Object.entries(meta.parts)) {
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, order);
    if (!filled) gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(bytes, split), gl.STATIC_DRAW);
    filled = true;
    [[gl.SHORT, 0], [gl.BYTE, 8], [gl.UNSIGNED_BYTE, 12]].forEach(([type, offset], i) => {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, 4, type, true, 16, base * 16 + offset);
    });
    parts[name] = { vao, first: first * 2, count };
  }
  return parts;
}

const MOST_LAMPS = 4;

function bigLamps(gl, { lamps = [], sky }) {
  const used = lamps.slice(0, MOST_LAMPS);
  const at_ = new Float32Array(MOST_LAMPS * 4).fill(1);
  used.forEach((l, i) => at_.set(l.at, i * 4));
  const shine = new Float32Array(MOST_LAMPS * 3);
  const level = (plates, group) => plates[group] ?? [1, 1, 1];
  return (at, plates) => {
    used.forEach((l, i) => shine.set(level(plates, l.g).map((v, k) => v * l.c[k]), i * 3));
    gl.uniform4fv(at.lamps, at_);
    gl.uniform3fv(at.shine, shine);
    const by = sky ? level(plates, sky.g) : [1, 1, 1];
    gl.uniform3fv(at.above, by.map((v, k) => v * (sky?.above[k] ?? 0.1)));
    gl.uniform3fv(at.beside, by.map((v, k) => v * (sky?.beside[k] ?? 0.1)));
  };
}

export function createFleet(gl, meta, { movers, bytes }, path) {
  const parts = moverParts(gl, movers, bytes);
  const beside = meta.bulbs
    .map((b) => ({ ...b, away: path ? path.awayFrom(b.p) : NEAR }))
    .filter((b) => b.away < NEAR)
    .sort((a, b) => a.away - b.away)
    .slice(0, MOST);
  const spots = new Float32Array(MOST * 4);
  const tints = new Float32Array(MOST * 3);
  beside.forEach((b, i) => tints.set(b.c, i * 3));
  const shineOn = bigLamps(gl, meta);

  function draw(at, f) {
    beside.forEach((b, i) => spots.set([...b.p, 0.75 + 0.25 * Math.sin(f.time * 0.6 + i * 2.1)], i * 4));
    gl.uniform1f(at.scale, movers.scale);
    gl.uniform4fv(at.bulbs, spots);
    gl.uniform3fv(at.tints, tints);
    shineOn(at, f.plates);
    gl.uniform1f(at.lampOn, f.visitor.light.on);
    gl.uniform3fv(at.glowAt, f.visitor.light.at);
    gl.uniform3fv(at.glowColor, f.visitor.light.color);
    for (const m of f.visitor.movers) {
      const part = parts[m.part];
      gl.uniform3fv(at.at, m.at);
      gl.uniform1f(at.turn, m.turn ?? 0);
      gl.uniform1f(at.spin, m.spin ?? 0);
      gl.uniform1f(at.swing, m.swing ?? 0);
      gl.bindVertexArray(part.vao);
      gl.drawElements(gl.TRIANGLES, part.count, gl.UNSIGNED_SHORT, part.first);
    }
  }

  return { draw };
}
