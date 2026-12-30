export function context(canvas, options = {}) {
  const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: "low-power", ...options });
  if (!gl) return null;
  const drawable = gl.getExtension("EXT_color_buffer_float") || gl.getExtension("EXT_color_buffer_half_float");
  return drawable ? gl : null;
}

function shader(gl, type, source) {
  const s = gl.createShader(type);
  gl.shaderSource(s, `#version 300 es\nprecision highp float;\nprecision highp int;\n${source}`);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}

export function program(gl, vertex, fragment) {
  const p = gl.createProgram();
  gl.attachShader(p, shader(gl, gl.VERTEX_SHADER, vertex));
  gl.attachShader(p, shader(gl, gl.FRAGMENT_SHADER, fragment));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const at = {};
  const count = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < count; i++) {
    const name = gl.getActiveUniform(p, i).name.replace("[0]", "");
    at[name] = gl.getUniformLocation(p, name);
  }
  return { p, at };
}

export function texture(gl, w, h, { format = gl.RGBA16F, filter = gl.LINEAR, mips = false, data = null } = {}) {
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  if (data) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, data);
  else gl.texStorage2D(gl.TEXTURE_2D, mips ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1, format, w, h);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : filter);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}

export function stack(gl, { width, height }, count) {
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, gl.RGBA8, width, height, count);
  for (const [key, value] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D_ARRAY, key, value);
  return t;
}

export function layer(gl, t, i, picture) {
  gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
  gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, picture.width, picture.height, 1, gl.RGBA, gl.UNSIGNED_BYTE, picture);
}

export function target(gl, w, h, options = {}) {
  const tex = texture(gl, w, h, options);
  const fbo = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  const out = { tex, fbo, w, h, parts: [] };
  if (options.pair) {
    out.second = texture(gl, w, h, options);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, out.second, 0);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
  }
  if (options.depth) {
    out.draw = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, out.draw);
    const samples = Math.min(4, gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES)[0] || 0);
    for (const [slot, format] of [[gl.COLOR_ATTACHMENT0, gl.RGBA16F], [gl.DEPTH_ATTACHMENT, gl.DEPTH_COMPONENT24]]) {
      const rb = gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER, rb);
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, format, w, h);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, slot, gl.RENDERBUFFER, rb);
      out.parts.push(rb);
    }
  }
  return out;
}

export function release(gl, t) {
  if (!t) return;
  gl.deleteTexture(t.tex);
  if (t.second) gl.deleteTexture(t.second);
  gl.deleteFramebuffer(t.fbo);
  if (t.draw) gl.deleteFramebuffer(t.draw);
  t.parts.forEach((rb) => gl.deleteRenderbuffer(rb));
}

export function bind(gl, prog, inputs) {
  let unit = 0;
  for (const [name, value] of Object.entries(inputs)) {
    if (!prog.at[name]) continue;
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(value.layers ? gl.TEXTURE_2D_ARRAY : gl.TEXTURE_2D, value.layers ?? value);
    gl.uniform1i(prog.at[name], unit++);
  }
}
