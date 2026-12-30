const USUAL = { level: 1, pace: 0.9, depth: 0.5 };

function noise(i) {
  const v = Math.sin(i * 127.1 + 3.7) * 43758.5453;
  return v - Math.floor(v);
}

export function createBulbs(gl, bulbs, habits = {}) {
  const data = new Float32Array(bulbs.length * 12);
  bulbs.forEach((b, i) => {
    const { level, pace, depth } = { ...USUAL, ...habits[b.g] };
    const shimmer = noise(i + 900) > 0.72 ? 1.35 : 0.7;
    data.set([...b.p, b.s, ...b.c, 1, pace * (0.5 + noise(i)), noise(i + 400), Math.min(0.92, depth * shimmer), level], i * 12);
  });
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  for (let i = 0; i < 3; i++) {
    gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 48, i * 16);
    gl.vertexAttribDivisor(i, 1);
  }
  return { vao, count: bulbs.length };
}
